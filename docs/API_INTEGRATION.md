# TestPilot – API Integration Architecture (Day 16)

## 1. Overview
The React frontend (`http://localhost:5173`) communicates with the FastAPI backend (`http://localhost:8000`) over RESTful HTTP+JSON using a centralized **Axios** client (`frontend/src/api/client.ts`).

---

## 2. Environment Configuration
Frontend configuration lives in `frontend/.env` (template in `frontend/.env.example`):
```ini
VITE_API_BASE_URL=http://localhost:8000
```
- No secrets or JWT signing keys are ever stored in frontend code.
- CORS is configured in `backend/app/core/config.py` allowing `http://localhost:5173` and `http://127.0.0.1:5173`.

---

## 3. Authentication Flow (JWT Bearer)
1. **Register (`POST /api/auth/register`):** Sends `{ username, email, password }`; backend hashes with Argon2id.
2. **Login (`POST /api/auth/login`):** Sends `application/x-www-form-urlencoded` (`username`, `password`); backend returns `{ "access_token": "<jwt>", "token_type": "bearer" }`.
3. **Token Storage & Security Note:** The token is stored in `localStorage` (`testpilot_token`) to match the existing OAuth2 Bearer backend contract. *Limitation:* `localStorage` is readable by same-origin JavaScript if an XSS vulnerability exists; `HttpOnly; Secure; SameSite` cookies are recommended for production hardening.
4. **Request Interceptor:** Automatically attaches `Authorization: Bearer <token>` to every outgoing Axios request.
5. **Session Expiry (`401`):** Response interceptor clears `testpilot_token` and dispatches `testpilot:unauthorized`, redirecting the user to `/login`.

---

## 4. Connected API Endpoints
| Feature | Method & Path | Module |
|---|---|---|
| Register / Login / Me | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` | `authApi.ts` |
| Dashboard Summary | `GET /api/dashboard/summary` | `executionApi.ts` |
| List / Create / Delete Projects | `GET /api/projects`, `POST /api/projects`, `DELETE /api/projects/{id}` | `projectApi.ts` |
| Secure ZIP Upload | `POST /api/projects/upload` (`multipart/form-data`) | `projectApi.ts` |
| Static AST Analysis | `POST /api/projects/{id}/analyze` | `projectApi.ts` |
| Run Pytest in Sandbox | `POST /api/projects/{id}/run-tests` | `executionApi.ts` |
| User Executions History | `GET /api/executions?page=1&page_size=10&status=...` | `executionApi.ts` |
| Execution Detail | `GET /api/projects/{id}/executions/{execution_id}` | `executionApi.ts` |

---

## 5. Error-Handling Strategy
`extractApiErrorMessage(err)` in `frontend/src/api/client.ts` normalizes:
- `400` Bad Request / ZIP validation errors
- `401` Unauthorized / expired JWT
- `403` Forbidden (cross-user access blocked on backend)
- `404` Not Found
- `413` Payload Too Large (> 10 MB)
- `422` Pydantic Validation Errors
- `500` Internal Server Error, Network Errors, and Timeouts (`ECONNABORTED`)
