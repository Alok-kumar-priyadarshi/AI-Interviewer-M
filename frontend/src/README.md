# Source code of the website

| File or folder | Job |
|---|---|
| `main.jsx` | Starts the app |
| `App.jsx` | Login state, menu, and which page belongs to which address |
| `api.js` | All calls to the backend, and the login token |
| `useLoad.js` | Loads the data of a page, and handles errors. Data from before is shown at once, and renewed behind it |
| `voice.js` | Reads texts aloud. Prepares the voice in advance, and uses the browser's voice if the service fails |
| `styles.css` | All styles. The colors for light and dark are at the top |
| [pages](pages/README.md) | One file for each page |
| [components](components/README.md) | Parts that the pages use |

## Common changes

- **Add a page:** create it in `pages`, then add its address to the routes in `App.jsx`.
- **Call a new route of the backend:** add a function to `api.js`, and use it in the page. Pages never call `fetch`
  themselves.
- **Change a color:** change it at the top of `styles.css`. Each has a light and a dark value.
- **Keep the style:** plain blocks with a thin border, and one accent color for the main button, links and the chosen
  item. No shadows or color gradients.
- **Change the interviewer's voice:** this is a setting of the Speech service, not of the website.
