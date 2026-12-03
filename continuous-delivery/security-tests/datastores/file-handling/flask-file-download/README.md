# Example: File Download - Preventing Path Traversal

In this example, we implement a small Flask web application that lets a
client download files from a fixed `images` directory.

The service uses Flask's `send_from_directory()` function, which is the
**secure** way to serve files based on user input. It builds the file path
with a safe join that rejects any path trying to escape the configured
directory, so it is **not** vulnerable to path traversal attacks.

This is the secure counterpart to the `path-traversal` example, which shows
how a naive implementation can be attacked.

## Start the Service

We start the web application from the command line:
```
$ python file_service.py
```

## Download a File

We can download one of the files in the `images` directory and save it
under a chosen name with the `--output` option:
```bash
$ curl --output cat1.jpeg http://localhost:8080/cat1.jpeg
```

Requesting a file that does not exist returns `404 Not Found`.


## Path Traversal Is Blocked

An attacker might try to read files outside the `images` directory by using
`..` to move up the directory tree, for example:
```bash
$ curl -i "http://localhost:8080/%2e%2e%2ffile_service.py"
$ curl -i "http://localhost:8080/..%2f..%2f..%2f..%2f..%2f..%2fetc%2fpasswd"
```

`send_from_directory()` detects that the resulting path would leave the
`images` directory and raises a `404 Not Found`, which the service returns
as a JSON message:
```
HTTP/1.1 404 NOT FOUND
Content-Type: application/json
Content-Length: 28

{"error":"File not found!"}
```

No file outside `images` can be reached.


## References

* [Flask: send_from_directory](https://flask.palletsprojects.com/en/stable/api/#flask.send_from_directory)

*Egon Teiniker, 2025-2026, GPL v3.0*
