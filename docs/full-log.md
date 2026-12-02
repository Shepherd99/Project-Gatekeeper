PROJECT GATEKEEPER: FULL DETAILED LOG
Chris Osigwe. Written in Chris's own voice for the final report. Status as of 25 November 2026.

PART A: LAB SETUP
- Windows PC running VirtualBox (hypervisor and management).
- Ubuntu VM (target): 192.168.56.103 on host-only adapter. NAT adapter for internet, through Wi-Fi.
- Kali VM (tester): 192.168.56.102 on host-only adapter, NAT for internet.
- Windows host: 192.168.56.1.
- Ping confirmed both directions.
- Splunk lab was discussed but left out of this project per the blueprint.

PART B: SAFETY RULES
- Vulnerable copy runs only on the host-only lab network.
- Attacks only from Kali to the Ubuntu target.
- Vulnerable folder labelled clearly.

PART C: MILESTONE 1 (secure skeleton)
Steps:
1. sudo apt update and upgrade on Ubuntu.
   Problem: "Could not get lock" from unattended-upgrades holding the dpkg lock. Fix: waited for it to finish.
   Problem: "Temporary failure resolving archive.ubuntu.com". Cause: Wi-Fi dropped, so NAT had no internet. Fix: reconnected Wi-Fi.
2. Installed python3, python3-venv, python3-pip, git.
3. Created ~/project-gatekeeper/secure.
4. Created venv, activated it, installed Flask.
   Problem: pip "Temporary failure in name resolution" (Wi-Fi). Fix: reconnected and reran pip install flask.
   Result: Flask 3.1.3 installed.
5. Wrote minimal app.py: index route, /protected route with temporary hard-coded login (admin / skeleton-only). Bound to 192.168.56.103:5000.
   Problem: nano Ctrl+O save confusion. Fix: Ctrl+O, Enter to confirm filename, then Ctrl+X.
6. Ran python app.py. Running on 192.168.56.103:5000.
7. Kali test: curl http://192.168.56.103:5000/ returned the skeleton message. curl -u admin:skeleton-only /protected returned the welcome message.
   Problem: Kali "Could not connect" when Ubuntu server had been stopped with Ctrl+C. Fix: restart python app.py.
8. Screenshots: app running, Kali responses.
Git was deferred to the end of the project by Chris's choice.

PART D: MILESTONE 2 (login, database, dashboard)
Steps:
1. pip install flask-sqlalchemy flask-login.
   Problem: Wi-Fi name-resolution failure on first attempt. Fix: reconnected and reran.
   Problem: typed "python app-py" instead of "python app.py". Fix: corrected.
   Result: flask-sqlalchemy 3.1.1, flask-login 0.6.3, sqlalchemy 2.1.9.
2. Replaced app.py with the Milestone 2 version: User model (id, username, password_hash), Werkzeug password hashing, Flask-Login, routes /, /register, /login, /dashboard, /logout. Database instance/gatekeeper.db. PAGE template used |safe at this stage.
   Problem: nano pasting errors (leftover old code, pasting the new file over the old). Fix: cleared the file and pasted the complete version.
3. Tested from Kali browser: registration, login, dashboard. Logged in as shepherd.
4. Password hash check:
   Problem: "sqlite3: command not found". Cause: sqlite3 not installed. Also typed extra words after the command ("first") and a wrong package name ("sqlite"). Fix: sudo apt install -y sqlite3.
   Result: password stored as scrypt hash (begins scrypt:32768:8:1$). Not plain text.
5. Wrong-password test:
   Problem: password manager kept autofilling the correct password, so a wrong one was hard to type.
   Result: Ubuntu log showed POST /login returning 200 for rejected attempts and 302 for success. Saved the terminal log as evidence.
6. Splunk check: investigated whether Flask logs reached Splunk. They did not. Decided the blueprint does not require Splunk forwarding, so it was left out.

PART E: MILESTONE 3 (vulnerable copy, port 5001)
Steps:
1. cp -r secure vulnerable.
   Problem: typed a tilde (~R) instead of a dash (-r). Fix: corrected.
2. Edited vulnerable/app.py to port 5001.
   Problem: "cd" typed together with "python app.py" in one line, and folder name misspelled ("vunerable"). Fix: separate commands.
3. Added flaws one per area, each marked with a VULN comment:
   - SQL injection: login lookup built by string concatenation (query = f"SELECT ... WHERE username = '{username}'").
   - Broken access control: /profile?id= route with no ownership check.
   - Authentication: weak password policy and no lockout.
   - XSS: unescaped username on dashboard.
   - CSRF: no token check on forms.
   - Session security: weak cookie settings.
   Problems during editing: pasted code in the wrong place, duplicate body lines, indentation errors, a dashboard function cut off on screen, and a missing body in the register form. Fix that worked every time: replace the whole file with the clean version.
   Problem: login form blank, showing only the title. Cause: body line lost its content. Fix: full file replacement.
4. Vulnerability map written to docs.

PART F: MILESTONE 4 (Kali test campaign on vulnerable copy)
1. SQL injection: username ' OR '1'='1' --, with a wrong password. Result: "Invalid username or password." The injection reached the query, but the password check still blocked login. Recorded as: query altered, authentication not bypassed.
   Also tested with a registered account and its correct password: logged in. Not proof of bypass.
2. Broken access control: logged in as one account, opened /profile?id=1 (Shepherd) and /profile?id=2 (another user). Both returned user details.
3. Authentication: registered weak password accounts. Repeated wrong passwords returned "Invalid username or password" with no lockout. Correct password then worked.
4. XSS: registered username <script>alert('XSS')</script>. Server returned 500 Internal Server Error. Ubuntu traceback showed the single quotes broke the SQL query. Then registered <b>test</b>. Dashboard showed test in bold, so HTML rendered unescaped.
5. CSRF: created csrf.html on Kali with a hidden form posting to /register. Problems: "heredoc" typed wrongly at first, file opened on wrong port (5001 vs 5000 confusion), and the first forged request was confirmed by a POST /register returning 302 on Ubuntu. Account csrfvictim created. Confirmed CSRF.
   Note: the login with csrfvictim and forgedpass1 returned invalid. The account existed, so the password in the form did not match. Not needed for the proof.
6. Session security: curl -i -X POST to /login. Set-Cookie showed HttpOnly and Path=/, with no Secure or SameSite flags.
   Problem: pasted curl into Firefox address bar by mistake. Fix: run curl in the Kali terminal.
   Problem: used placeholder YOURPASSWORD. Fix: used the real password.
 
PART G: MILESTONE 5 (fixes in secure app)
1. SQL injection: secure app uses ORM (User.query.filter_by), so already safe. No change.
2. XSS:
   - Removed |safe from PAGE template: {{ body }}.
   - Problem: forms and dashboard then displayed as raw HTML text. Fix: wrapped body in Markup(body) in each route.
   - Added escape() on username in dashboard body: from markupsafe import Markup, escape.
   - Retest: username <b>test</b> shows as plain text "Logged in as <b>test</b>." Fixed.
   - pip install flask-wtf.
   - Added from flask_wtf.csrf import CSRFProtect and csrf = CSRFProtect(app).
   - Added hidden csrf_token input to register and login forms.
   - Problems: broken body lines in register and login forms, indentation errors, typo "CSFFProtect" (fixed to CSRFProtect), an "unexpected indent" error in the return line.
   - Problem: every POST returned 400, "The CSRF session token is missing." The session cookie was stored in the browser (confirmed in Storage tab). Curl Set-Cookie showed the session cookie being issued after the session init line was added.
   - Attempts that did not fix it: adding session["csrf_init"] = True, adding session to the flask import, clearing cookies, private windows, moving csrf = CSRFProtect(app) sits below the SECRET_KEY line and the SESSION_COOKIE settings, just before db = SQLAlchemy(app).
