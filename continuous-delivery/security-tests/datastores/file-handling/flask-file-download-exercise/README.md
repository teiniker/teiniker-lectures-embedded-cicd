# Exercise: File Download - Path Traversal

In this exercise, we have a small Flask web application that lets a client
download files from a fixed `images` directory.

The current implementation is **vulnerable to path traversal**: the
user-supplied filename is joined to the directory and passed to `send_file()`
without any validation. An attacker can use `..` to read files outside the
`images` directory.

Your task is described in `TODO.txt`: add a mitigation so that only files
inside the `images` directory can be downloaded.

The solution is implemented in the sibling `flask-file-download` project.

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

## The Path Traversal Attack

An attacker can read files outside the `images` directory by using `..` to
move up the directory tree, for example:
```bash
$ curl -i "http://localhost:8080/..%2ffile_service.py"
$ curl -i "http://localhost:8080/..%2f..%2f..%2f..%2f..%2fetc%2fpasswd"
```

Because the filename is not validated, the application happily serves the
requested file, leaking its content. The first request reads
`file_service.py` from the parent directory. The number of `..` segments
needed to reach a system file like `/etc/passwd` depends on where the
application is started. Fix this (see `TODO.txt`).

## References

* [Flask: send_from_directory](https://flask.palletsprojects.com/en/stable/api/#flask.send_from_directory)

* [Flask: send_file](https://flask.palletsprojects.com/en/stable/api/#flask.send_file)

*Egon Teiniker, 2025-2026, GPL v3.0*
