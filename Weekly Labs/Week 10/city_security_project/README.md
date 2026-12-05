# City Security Project

## Submission Evidence

### Login page
![Login page](screenshots/02_login_page.png)

### Map with city editor (signed in as admin)
![Map with city editor](screenshots/01_map_with_editor.png)

### Polygon search result (logged in)
![Polygon search result](screenshots/04_polygon_search_logged_in.png)

### Anonymous polygon search → 401 Unauthorized
![Anonymous 401](screenshots/05_anonymous_401.png)

### Tests passing (10/10)
![Tests passing](screenshots/03_tests_passing.png)

## Discussion

**If city creation and editing need separate roles, which Django permissions would you grant each?**

For creation I would grant the `add_advancedcity` permission only, and for editing I would grant `change_advancedcity` only. In practice I would create two Django groups — for example `city_creators` and `city_editors` — assign the matching permission to each group, then assign users to whichever group fits their role. This way a user who can only create cities cannot modify existing ones, and vice versa, which follows the principle of least privilege.

**What changes if a token is stolen?**

If an attacker steals a session cookie they can send requests to the API as the legitimate user until the session expires, because the server cannot tell the difference between the real user and the attacker. The CSRF token does not help here because both the session cookie and the CSRF token would be available to the attacker at the same time. To reduce this risk the application should set `SESSION_COOKIE_SECURE=True` and `SESSION_COOKIE_HTTPONLY=True` so the cookie is only sent over HTTPS and cannot be read by JavaScript, and session expiry should be kept short.

**Why does disabling the edit button not stop a direct API request?**

The edit button is a client-side HTML element. Anyone can bypass it by sending a request directly using a tool like `curl`, Postman, or the browser DevTools, completely ignoring what the UI shows. This is why all security checks must be enforced on the server side — in this project that is done through the `@api_login_required` decorator and the Django permission checks inside `city_write`. The UI is just a convenience layer, not a security boundary.
