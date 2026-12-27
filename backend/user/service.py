"""What each route does."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import Delete, Insert, delete, func, insert, literal, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

import other_services
from auth import create_session_token, hash_password, hash_session_token, password_matches
from models import LoginAttempt, LoginSession, User
from schemas import RegisterRequest

SESSION_LIFETIME = timedelta(days=7)
MAX_REGISTRATIONS_PER_HOUR = 5
MAX_LOGINS = 5  # In 15 minutes, for one email from one IP address
MAX_LOGINS_PER_IP = 30
EMAIL_EXISTS = "An account with this email already exists."


async def register(db: AsyncSession, data: RegisterRequest, ip: str) -> tuple[User, str]:
    """Create an account and log in. Returns the user and the session token."""
    email = data.email.lower()
    if await _check_attempt(db, "register", email, ip):
        raise HTTPException(409, EMAIL_EXISTS)
    user = User(
        id=uuid4(),
        email=email,
        password_hash=await hash_password(data.password.get_secret_value()),
        name=data.name,
        consent_at=datetime.now(UTC),
    )
    new_user = insert(User).values(
        id=user.id,
        email=user.email,
        password_hash=user.password_hash,
        name=user.name,
        consent_at=user.consent_at,
    )
    try:
        return user, await _start_session(db, user.id, new_user)
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(409, EMAIL_EXISTS) from error


async def login(db: AsyncSession, email: str, password: str, ip: str) -> tuple[User, str]:
    email = email.lower()
    user = await _check_attempt(db, "login", email, ip)
    if not await password_matches(password, user.password_hash if user else None):
        raise HTTPException(401, "The email or password is wrong.")
    return user, await _start_session(db, user.id, _forget_attempts(email, ip))


async def refresh(db: AsyncSession, token: str | None) -> User:
    user = await db.scalar(
        select(User)
        .join(LoginSession)
        .where(
            LoginSession.token_hash == hash_session_token(token or ""),
            LoginSession.expires_at > datetime.now(UTC),
        )
    )
    if user is None:
        raise HTTPException(401, "Please log in.")
    return user


async def logout(db: AsyncSession, token: str | None) -> None:
    await db.execute(delete(LoginSession).where(LoginSession.token_hash == hash_session_token(token or "")))
    await db.commit()


async def get_user(db: AsyncSession, user_id: UUID) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(401, "Please log in.")
    return user


async def delete_account(db: AsyncSession, user_id: UUID, password: str, ip: str) -> None:
    user = await get_user(db, user_id)
    await _check_attempt(db, "login", user.email, ip)
    if not await password_matches(password, user.password_hash):
        raise HTTPException(403, "The password is wrong.")
    # The account goes last. If a service fails, the user still has an account and can try again.
    if not await other_services.delete_user_data(user_id):
        raise HTTPException(503, "Your account could not be deleted yet. Please try again.")
    await db.execute(
        delete(User).where(User.id == user_id).add_cte(_forget_attempts(user.email, ip).cte("attempts"))
    )
    await db.commit()


async def _start_session(db: AsyncSession, user_id: UUID, also: Insert | Delete) -> str:
    """Save a new login, together with one other change. Old logins and attempts are cleaned up."""
    token = create_session_token()
    now = datetime.now(UTC)
    new_session = insert(LoginSession).values(
        id=uuid4(), user_id=user_id, token_hash=hash_session_token(token), expires_at=now + SESSION_LIFETIME
    )
    await db.execute(
        new_session.add_cte(
            also.cte("also"),
            delete(LoginSession).where(LoginSession.expires_at < now).cte("old_sessions"),
            delete(LoginAttempt).where(LoginAttempt.created_at < now - timedelta(days=1)).cte("old_attempts"),
        )
    )
    await db.commit()
    return token


async def _check_attempt(db: AsyncSession, action: str, email: str, ip: str) -> User | None:
    """Refuse too many attempts. Returns the user with this email, if there is one.

    The attempt is saved first and counted afterwards, so attempts at the same moment all count.
    """
    now = datetime.now(UTC)
    db.add(LoginAttempt(action=action, email=email, ip=ip, created_at=now))
    await db.commit()

    window = timedelta(hours=1) if action == "register" else timedelta(minutes=15)
    from_this_ip = (
        select(func.count())
        .select_from(LoginAttempt)
        .where(LoginAttempt.action == action, LoginAttempt.ip == ip, LoginAttempt.created_at > now - window)
    )
    for_this_email = from_this_ip.where(LoginAttempt.email == email)
    one_row = select(literal(1)).subquery()
    query = select(User, from_this_ip.scalar_subquery(), for_this_email.scalar_subquery()).select_from(
        one_row.outerjoin(User, User.email == email)
    )
    user, by_ip, by_email = (await db.execute(query)).one()
    if action == "register":
        too_many = by_ip > MAX_REGISTRATIONS_PER_HOUR
    else:
        too_many = by_email > MAX_LOGINS or by_ip > MAX_LOGINS_PER_IP
    if too_many:
        raise HTTPException(429, "Too many attempts. Please wait a while and try again.")
    return user


def _forget_attempts(email: str, ip: str) -> Delete:
    """After the right password, earlier mistakes no longer count."""
    return delete(LoginAttempt).where(
        LoginAttempt.action == "login", LoginAttempt.email == email, LoginAttempt.ip == ip
    )
