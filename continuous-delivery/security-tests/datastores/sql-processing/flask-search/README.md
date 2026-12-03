# Example: User Search - Preventing SQL Injection

In this example, we implement a simple Flask web application with a search
page that looks up a user by name in an SQLite database.

The application uses a **parameterized query** (prepared statement) to build
the SQL statement. This is the recommended way to prevent SQL injection: the
user input is always treated as data and can never change the structure of
the query.

## Start the Service

We start the web application from the command line:
```
$ python search_app.py
```

Then we open the search page in a browser:
```
http://localhost:8080/
```

## Search for a User

When we enter the username `homer` into the search field, the application
runs the following query, passing the input as a bound parameter (`?`):
```sql
SELECT id, username, email FROM users WHERE username = ?
```

and displays the matching user:

| id | username | email                         |
|----|----------|-------------------------------|
| 1  | homer    | homer.simpson@springfield.com |

If we search for a username that does not exist (e.g. `moe`), the
application shows the message `User not found`.

## The Risk: SQL Injection

A common but **insecure** way to build the query is to concatenate the user
input directly into the SQL string:
```python
sql = "SELECT id, username, email FROM users WHERE username = '" \
    + username + "'"
```

With string concatenation, an attacker can change the meaning of the query.
For example, entering the text:
```
' OR '1'='1
```

would turn the statement into:
```sql
SELECT id, username, email FROM users WHERE username = '' OR '1'='1'
```

The condition `'1'='1'` is always true, so the query would return **all**
users. A `UNION SELECT` could even read the `password` column:
```
nobody' UNION SELECT id, username, password FROM users --
```

## The Mitigation: Parameterized Queries

The application builds the query with a placeholder (`?`) and passes the
user input as a separate parameter:
```python
sql = "SELECT id, username, email FROM users WHERE username = ?"
cursor.execute(sql, (username,))
```

The database driver sends the SQL statement and the data separately, so the
input is never interpreted as part of the query. The injection attempts
above now simply search for a user whose name is literally
`' OR '1'='1`, which does not exist, and the page shows `User not found`.

## Verify with SQLMap

We can use `sqlmap` to confirm that the service is no longer vulnerable.
Because the search form uses a POST request, we pass the form data with the
`--data` option:
```bash
$ sqlmap -u "http://localhost:8080/" --data="username=homer" --batch --flush-session

[WARNING] heuristic (basic) test shows that POST parameter 'username' might not be injectable
[WARNING] POST parameter 'username' does not seem to be injectable
[ERROR] all tested parameters do not appear to be injectable.
```

Running the same scan against the insecure (string concatenation) version
reports the `username` parameter as injectable via boolean-based,
time-based, and UNION-based techniques.

*Egon Teiniker, 2020-2026, GPL v3.0*
