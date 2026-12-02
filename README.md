# Project Gatekeeper: Securing a Flask Login Application

**Author:** Christopher Chinedu Osigwe
**Tools:** Flask, Ubuntu, Kali Linux, SQLite, VirtualBox, curl, Firefox
**Date of this write-up:** 29 November 2026

---

## Summary

I built a small Flask login application on Ubuntu, attacked it from Kali Linux, fixed the weaknesses I found, and retested the fixes. I produced two versions: a secure app, which is the version I maintain, and a vulnerable training copy with six deliberate flaws, which I ran only on my own isolated lab network.

The six areas I tested were SQL injection, broken access control, authentication, cross-site scripting (XSS), cross-site request forgery (CSRF), and session security.

| Area | Vulnerable copy | Secure app | Result |
|---|---|---|---|
| SQL injection | Query altered, login not bypassed | ORM-built queries, no effect | Safe |
| Broken access control | Any user's profile readable by ID | No `/profile` route | Not applicable |
| Authentication | Weak passwords accepted, no lockout | 12-character rule, 5-try lockout | Fixed |
| XSS | HTML rendered unescaped | Input escaped, shown as text | Fixed |
| CSRF | Forged registration created an account | Token on forms; register and login exempt | Not fully fixed |
| Session security | Cookie lacked Secure and SameSite | HttpOnly and SameSite added, Secure off (HTTP lab) | Partly fixed |

Four of the six areas are sorted: three are fixed or safe, and one doesn't apply to the secure app. The other two are only partly done. The gaps are listed under Known limitations below.

---

## Lab environment

Everything runs on one Windows PC in VirtualBox, with two virtual machines:

- **Ubuntu (target):** `192.168.56.103`
- **Kali Linux (tester):** `192.168.56.102`

Each VM has a NAT adapter for updates and a host-only adapter for lab traffic. The Windows host is `192.168.56.1`. I confirmed connectivity with ping in both directions before testing began.

Three rules govern the lab:

1. The vulnerable app runs only on the host-only network.
2. Attack traffic goes only from Kali to Ubuntu.
3. The vulnerable copy lives in its own clearly labelled folder, separate from the secure app.

---

## Application design

**Secure app (port 5000).** A Flask application using Flask-SQLAlchemy for the SQLite database and Flask-Login for session handling. It provides registration, login, a dashboard restricted to logged-in users, and logout. Passwords are never stored in plain text. I checked the database and confirmed each password is saved as a scrypt hash.

**Vulnerable copy (port 5001).** A copy of the secure app with one deliberate flaw per test area, each marked with a comment in the code:

- **SQL injection:** the login query is built by joining strings.
- **Broken access control:** `/profile?id=` returns any user's details with no ownership check.
- **Authentication:** weak password rule and no lockout.
- **XSS:** the username is printed without escaping.
- **CSRF:** forms have no token check.
- **Session security:** cookies set without the stronger flags.

Both apps listen on the Ubuntu host-only address, so they run side by side and I can compare them directly.

---

## Testing and fixes

Each test was run from Kali, using the browser or curl, and I recorded the input and the result.

**SQL injection**

*Test:* I entered `' OR '1'='1' --` as the username on the vulnerable login.
*Finding:* The injection reached the query, but the password check still blocked the login, so authentication was not bypassed.
*Fix:* None needed. The secure app uses the ORM, which builds queries safely.

**Broken access control**

*Test:* I logged in as one user and requested `/profile?id=1` and `/profile?id=2`.
*Finding:* Both returned user details, so the app never checked who was asking.
*Fix:* The secure app has no `/profile` route, so this area does not apply to it.

**Authentication**

*Test:* I registered with a weak password and made repeated wrong login attempts.
*Finding:* The weak password was accepted and the account was never locked. The Ubuntu log shows the repeated attempts.
*Fix:* Passwords now need at least 12 characters and cannot be only letters or only digits. After five wrong attempts, that username is blocked for 300 seconds, while other accounts are unaffected.

**Cross-site scripting (XSS)**

*Test:* I registered the username <b>test</b> on the vulnerable app.
*Finding:* It rendered in bold on the dashboard, confirming the output was not escaped.
*Fix:* I removed `|safe` from the template, wrapped trusted HTML in `Markup()`, and escaped the username with `escape()`. In the secure app, `test` now displays as plain text.

**Cross-site request forgery (CSRF)**

*Test:* I hosted a page on Kali, `csrf.html`, containing a hidden form that submitted a registration to the vulnerable app.
*Finding:* The app returned a `302` and created the account.
*Fix:* I added `CSRFProtect` and a hidden token to the forms. Register and login kept failing with "The CSRF session token is missing," so those two routes are currently marked `@csrf.exempt`. All other forms remain protected. This is an open gap.

**Session security**

*Test:* I inspected the response headers with `curl -i`.
*Finding:* The session cookie had `HttpOnly` but no `Secure` or `SameSite`.
*Fix:* I enabled `SESSION_COOKIE_HTTPONLY` and set `SESSION_COOKIE_SAMESITE = "Lax"`. `SESSION_COOKIE_SECURE` is off because the lab runs over plain HTTP.

---

## Known limitations

- **CSRF:** the register and login routes are exempt from token checks and still need a proper fix.
- **Secure cookie flag:** disabled because the lab uses HTTP. It must be enabled behind HTTPS.
- **Server:** the Flask development server is not suitable for real users.
- **Lockout:** stored in memory, so restarting the app clears it.

---

## How to read this repo

**Repo folders**

- [Lab screenshots](images/)
- [Secure app code](secure/)
- [Vulnerable app code](vulnerable/)
- [Vulnerability map](docs/vulnerability-map.md)
- [Full log](docs/full-log.md)
- [CSRF test page](csrf.html)

## Milestone 1: Setup

Milestone 1 built the secure app skeleton on Ubuntu and checked that Kali could reach it. I created a project folder, installed Python and the tools I needed, and set up a virtual environment with Flask.

I wrote a minimal app.py with an index page and a protected page with a temporary login. It runs on the Ubuntu host-only address on port 5000.

I started the app and tested it from Kali with curl. The index route returned the skeleton message, and the protected route returned the welcome message after a login.

Lesson: the server must be running for Kali to reach it, so a stopped server looks the same as a broken network.

- [Flask install and app running](images/01-milestone1-flask-install-and-running.png)
- [Kali curl responses](images/01b-milestone1-kali-curl.png)

## Milestone 2: Login, database and dashboard

Milestone 2 turned the skeleton into a real login system. I used Flask-SQLAlchemy to store users in an SQLite database, and Flask-Login to keep track of who was logged in. Each user has an ID, a username and a password hash.

I replaced app.py with the full Milestone 2 version, covering registration, login, the dashboard and logout.

I tested from the Kali browser, registered an account, logged in as shepherd, and reached the dashboard.

To check how passwords are stored, I opened the database and looked at the stored value. It begins with scrypt, which means the password is hashed and not plain text. Lesson: a database should never hold readable passwords, because anyone who gets the file would have every login.

For the wrong-password test, the Ubuntu log showed a 200 response for rejected logins and a 302 for the successful one, and I saved that log as evidence.

- [Dashboard after login](images/02-dashboard.png)
- [Password stored as a hash](images/03-milestone2-password-hash.png)
- [Rejected logins in the Ubuntu log](images/04-milestone2-wrong-password-log.png)

## Milestone 3: Vulnerable copy

Milestone 3 made the vulnerable copy on port 5001. I copied the secure folder and changed the port in the copy, so both apps run side by side for comparison.

I added six deliberate flaws, one per test area, and marked each one with a comment in the code: SQL injection in the login query, broken access control on the profile route, weak password rules with no lockout, unescaped output on the dashboard, no CSRF token check, and weak cookie settings.

Each flaw was added to the copy only, so the secure app stayed unchanged. I wrote the vulnerability map to the docs folder to record where each flaw is and how it was caused.

- [Vulnerable app running on port 5001](images/03b-milestone3-vulnerable-running.png)
- [Vulnerability map](docs/vulnerability-map.md)


## Milestone 4: Attack tests

Milestone 4 was the test campaign. I ran each attack from Kali against the vulnerable copy on port 5001, then recorded the result.

For SQL injection, I entered a payload in the username field. The injection reached the query, but the password check still blocked the login, so authentication was not bypassed.

For broken access control, I logged in as one user and opened the profile pages for user IDs 1 and 2. Both returned user details, so the app never checked who was asking.

For authentication, I registered a weak password and made repeated wrong login attempts. The account was never locked, and the correct password still worked.

For XSS, I registered the username test. It showed in bold on the dashboard, which confirmed the output was not escaped.

For CSRF, I hosted a page on Kali with a hidden form that submitted a registration. The app returned a 302 and created the account.

For session security, I used curl to check the response headers. The session cookie had HttpOnly but no Secure or SameSite flags.

- [SQL injection payload rejected](images/04a-sqli-invalid-login.png)
- [Profile for user ID 1](images/04b-profile-id-1.png)
- [Profile for user ID 2](images/04c-profile-id-2.png)
- [Repeated failed logins](images/04d-auth-repeated-logins.png)
- [XSS, username shown in bold](images/04e-xss-bold-dashboard.png)
- [CSRF forged registration in the log](images/04f-csrf-302-log.png)
- [Set-Cookie header with HttpOnly only](images/04g-cookie-headers.png)


## Milestone 5: Fixes

Milestone 5 fixed the weaknesses in the secure app. I made the changes one area at a time and retested each one.

For XSS, I removed the unsafe |safe filter from the template. The username is now escaped before it is shown on the dashboard, so tags like <b>test</b> appear as plain text.

For CSRF, I added CSRFProtect and a hidden token to the forms. Register and login kept failing with "The CSRF session token is missing," so those two routes are currently exempt. This is an open gap.

For authentication, I added a 12-character password rule and blocked passwords that are only letters or only digits. I also added a lockout: after five failed attempts, that username is blocked for 300 seconds.

For session security, I enabled HttpOnly and set SameSite to Lax. The Secure flag is off because the lab runs over plain HTTP.

SQL injection needed no change, because the secure app builds its queries with the ORM.

- [XSS fixed, tags shown as text](images/05a-xss-fixed-dashboard.png)
- [Password rule refusing a weak password](images/05c-password-rule-refused.png)
- [Lockout after repeated failures](images/05d-lockout-message.png)
- [Set-Cookie header with HttpOnly and SameSite](images/05e-cookie-samesite.png)


## Milestone 6: Retest

After the fixes, I retested each area. Five of the six areas are fixed, safe or not applicable. CSRF is not fully fixed, because the register and login routes are still exempt from the token check. The session cookie is partly fixed, since HttpOnly and SameSite are set but Secure is off for the HTTP lab.

- [CSRF retest, 400 on the secure app](images/06a-csrf-retest-400.png)

---

## Responsible use

The vulnerable copy contains intentional security flaws. Run it only on an isolated lab network that you own, and never expose it to the internet.


