### 1. What Dependency Injection gives us (4 lines)
1. **Decoupling:** Separates resource creation (DB sessions, LLM clients) from route business logic.
2. **Resource Sharing:** Allows heavy objects like LLM clients to be initialized once and shared across requests.
3. **Easy Testing:** Enables effortless swapping of real databases and APIs with fakes using `dependency_overrides`.
4. **Clean Code:** Eliminates repetitive setup and teardown boilerplate inside every endpoint.

### 2. Why never use `allow_origins=['*']` with credentials (2 lines)
1. Browsers strictly block responses if `Access-Control-Allow-Origin` is `*` when `allow_credentials=True` for security reasons.
2. Allowing any origin with credentials exposes authenticated user sessions and cookies to malicious Cross-Site Request Forgery (CSRF) attacks.
