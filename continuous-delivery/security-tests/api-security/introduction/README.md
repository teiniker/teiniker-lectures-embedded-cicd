# API Security

REST services expose the data and the functions of an application over the
network. Clients can be web applications, mobile apps, embedded devices, or
other services. This makes REST services an attractive target:

* They provide **direct access to data** and business functions.
* They are easy to analyze, because they use standard formats such as HTTP and
    JSON, and requests can be created with simple tools like `curl`.
* An attacker doesn't have to use our client. Every check that is implemented
    only in the client can be bypassed. Therefore, **all security checks must
    be implemented in the service**.

REST services are **stateless**: the server doesn't remember previous requests.
As a consequence, every single request must contain the credentials of the
client, and every single request must be checked.


## Overview

The following mechanisms are the basis for a secure REST service:

| Mechanism        | Question                          | On failure       |
|------------------|-----------------------------------|------------------|
| TLS              | Can others read or modify data?   | No connection    |
| Authentication   | Who is the client?                | 401 Unauthorized |
| Authorization    | What is the client allowed to do? | 403 Forbidden    |
| Input validation | Is the received data valid?       | 400 Bad Request  |

A request has to pass these checks **in this order**. The mechanisms depend on
each other:

* Without TLS, an attacker can read the credentials used for authentication.
* Without authentication, the service doesn't know whose permissions it has to
    check.
* Without authorization, every user can do everything.

Note that the name of the status code **401 Unauthorized** is misleading. It
means that the client is **not authenticated**. If the client is known, but has
no permission, the service returns **403 Forbidden**.

The most common vulnerabilities of APIs are described in the
[OWASP API Security Top 10](OWASP-API-Security-Top10.md). Three of the first
five risks are caused by missing or wrong **authorization**.


## Transport Layer Security

HTTP sends all data as **plain text**. We can show this with a simple
experiment. Instead of a web service, we start `nc` (netcat), which only
displays the received request:

```bash
# Terminal 1
$ nc -l -p 8080

# Terminal 2
$ curl -u student:student http://localhost:8080/articles
```

In terminal 1, we can see the complete request, including the credentials:

```
GET /articles HTTP/1.1
Host: localhost:8080
Authorization: Basic c3R1ZGVudDpzdHVkZW50
User-Agent: curl/8.14.1
Accept: */*
```

Everyone who can observe the network traffic can read this data. With HTTPS,
the HTTP messages are sent over a TLS connection, which has these benefits:

* **Confidentiality**: The data is encrypted. This includes the path, the
    headers, and the body of a request.
* **Integrity**: Modified requests and responses are detected.
* **Authentication of the server**: The service proves its identity with a
    certificate. Thus, the client doesn't send its credentials to the wrong
    server.

TLS is very important for REST services, because the credentials are part of
**every request**. An attacker who can read a single request can use the
credentials for their own requests.

What to consider:

* Use HTTPS for **all** services, including internal ones.
* Don't send secrets as part of the URL, for example `/articles?key=abc123`.
    The URL is encrypted during the transport, but it is often stored in the
    log files of servers and proxies.
* **Verify the certificate**. The examples use self-signed certificates, which
    are rejected by default:

    ```bash
    $ curl https://localhost:8443/articles
    curl: (60) SSL certificate problem: self-signed certificate
    ```

    With the options `-k` (curl) and `verify=False` (Python), the certificate
    is not verified. This is acceptable for local tests, but **never in
    production**.
* TLS protects only the connection. It doesn't check who the client is or what
    the client is allowed to do.

_Examples_:
* [Introduction to TLS](../tls/introduction/README.md)
* [article-service-tls](../tls/article-service-tls/README.md)


## Basic Authentication

**HTTP Basic Authentication** is the simplest way to authenticate a client. The
client sends a user name and a password in the header of each request:

```
Authorization: Basic c3R1ZGVudDpzdHVkZW50
```

Basic Authentication has some benefits:

* It is a **standard** (RFC 7617), which is supported by almost all HTTP
    clients, libraries, and servers.
* It is **easy to implement and to understand**. There is no login request, no
    session, and no token that has to be managed.
* It is **stateless**, so it fits well with the REST architecture.
* It can be used in scripts, tests, and simple embedded devices.

If the credentials are missing or wrong, the service returns the status code
401. The header `WWW-Authenticate` tells the client which method to use:

```bash
$ curl -i -k https://localhost:8443/articles
HTTP/1.1 401 UNAUTHORIZED
WWW-Authenticate: Basic realm="Authentication Required"

$ curl -i -k -u student:student https://localhost:8443/articles
HTTP/1.1 200 OK
```

### Limitations

* Base64 is an **encoding, not an encryption**. Everyone can decode it:

    ```bash
    $ echo c3R1ZGVudDpzdHVkZW50 | base64 -d
    student:student
    ```

    Therefore, Basic Authentication must be used **only with HTTPS**.
* The password is sent with **every request**, and the client has to store it.
* The credentials don't expire. They are valid until the password is changed.
* There is no protection against **password guessing**. The service has to limit
    the number of failed attempts.

### What to Consider

* Store passwords on the server only as **salted hash values**, using an
    algorithm that was designed for passwords. In Flask, we can use
    `generate_password_hash()` and `check_password_hash()`.
* Don't write passwords into the source code, as we do in our simple examples.
* Don't tell the client if the user name or the password was wrong.

### Alternatives

For larger systems, **tokens** are often a better choice. With JSON Web Tokens
(JWT), the client sends the password only once to log in. After that, it uses a
signed token that expires after a short time. Further methods such as API keys,
OAuth 2.0, and mutual TLS are described in the introduction to authentication.

_Examples_:
* [Introduction to Authentication](../authentication/introduction/README.md)
* [Basic Authentication](../authentication/introduction/BasicAuthentication.md)
* [flask-article-service-auth](../authentication/flask-article-service-auth/README.md)
* [article-service-auth-jwt](../authentication/article-service-auth-jwt/README.md)


## Authorization

After authentication, the service knows **who** the client is. Authorization
defines **what** this client is allowed to do. Without it, every user could
delete all articles.

### Role-Based Authorization

With role-based authorization, permissions are not assigned to individual users,
but to **roles**. Each user has one or more roles:

| Request                 | Role `user` | Role `admin` |
|-------------------------|-------------|--------------|
| `GET /articles`         | no          | yes          |
| `GET /articles/<id>`    | yes         | yes          |
| `POST /articles`        | no          | yes          |
| `PUT /articles/<id>`    | no          | yes          |
| `DELETE /articles/<id>` | no          | yes          |

This has the following benefits:

* **Simple administration**: A new user only needs the right role. If the tasks
    of a user change, we change the role and not a long list of permissions.
* **Least privilege**: Users get only the permissions they need. If an account
    is compromised, the damage is limited.
* **Clear rules**: A small table shows who is allowed to do what. This makes the
    rules easy to review and to test.
* **Separation from the business logic**: In Flask, a decorator is sufficient to
    protect a method:

    ```Python
    @app.route('/articles/<int:oid>', methods=['DELETE'])
    @auth.login_required(role="admin")
    def delete(oid):
        ...
    ```

In our example, `homer` has the role `user`, and `burns` has the role `admin`:

```bash
$ curl -i -k -u homer:duffbeer -X DELETE https://localhost:8443/articles/1
HTTP/1.1 403 FORBIDDEN

$ curl -i -k -u burns:money -X DELETE https://localhost:8443/articles/1
HTTP/1.1 204 NO CONTENT
```

### Object-Level Authorization

Roles are not always sufficient. If all customers have the role `user`, the role
doesn't prevent a customer from reading the orders of **other customers**, just
by changing the id in the URL:

```
GET /orders/1001      # my own order
GET /orders/1002      # the order of someone else
```

This problem is called **Broken Object Level Authorization**. It is number one
of the OWASP API Security Top 10. To prevent it, the service has to check the
permission for **each object**:

```Python
@app.route('/orders/<int:oid>', methods=['GET'])
@auth.login_required(role="user")
def find_order(oid):
    order = orders.get(oid)
    if order is None or order['owner'] != auth.current_user():
        return jsonify({'message': 'order not found'}), HTTPStatus.NOT_FOUND
    return jsonify(order), HTTPStatus.OK
```

The service returns 404 instead of 403, so an attacker can't find out which ids
exist.

Random ids (UUIDs) make it difficult to **guess** the id of an object. This is
a useful additional measure, but it doesn't replace the check: ids can become
known through links, log files, or other requests.

### What to Consider

* **Deny by default**: A new method should not be accessible until a permission
    has been defined.
* Never trust roles or user ids sent by the client, for example in the body of
    a request. Use only the identity from the authentication.
* Write **automated tests** that check forbidden requests too, and run them in
    the CI pipeline.

_Examples_:
* [Introduction to Authorization](../authorization/introduction/README.md)
* [flask-article-service-roles](../authorization/method-level/flask-article-service-roles/README.md)
* [flask-article-service-uuid](../authorization/object-level/flask-article-service-uuid/README.md)


## Further Measures

* **Validate all input**: Check the type, length, and range of all values. Even
    an authenticated user can send invalid or malicious data, for example a
    negative price.
* **Return only required data**: Don't send complete database records. They may
    contain internal fields such as password hashes.
* **Limit resources**: Restrict the number of requests per client, the size of
    requests, and the number of returned objects.
* **Don't reveal internal details**: Error messages must not contain stack
    traces or SQL statements. Never use `debug=True` in production, because the
    Flask debugger can be used to execute code on the server.
* **Use a production server**: The built-in server of Flask is intended for
    development only.
* **Log security events**, such as failed logins and denied requests, but never
    log passwords or tokens.
* **Keep dependencies up to date**, and scan them for known vulnerabilities.


## References

* [OWASP API Security Top 10 - 2023](https://owasp.org/API-Security/editions/2023/en/0x11-t10/)
* [OWASP: REST Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html)
* [OWASP: Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
* [RFC 7617: The 'Basic' HTTP Authentication Scheme](https://datatracker.ietf.org/doc/html/rfc7617)
* [RFC 9110: HTTP Semantics](https://datatracker.ietf.org/doc/html/rfc9110)
* [Flask-HTTPAuth](https://flask-httpauth.readthedocs.io/en/latest/)

* Prabath Siriwardena. **Advanced API Security**. Apress 2019
* Prabath Siriwardena, Nuwan Dias. **Microservices Security in Action**.
    MANNING 2020

_Egon Teiniker, 2025-2026, GPL v3.0_
