/** Base URL of the FastAPI backend, e.g. http://localhost:8000/api (set REACT_APP_API_URL to override). */
export const API_URL: string = (process.env.REACT_APP_API_URL || 'http://localhost:8000/api').replace(/\/$/, '');
