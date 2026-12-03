## Setup John the Ripper

We can either use [Kali Linux](https://drive.google.com/drive/folders/1AzsF4Mvh1HJ8k6OW5W5hQ5CF0HdqA51l) in a virtual machine, or build John
the Ripper from source:

```bash
$ git clone https://github.com/openwall/john.git
$ cd john/src
$ ./configure && make
```

In `.bashrc` add the following lines:

```bash
export JOHN_HOME=/home/student/github/john
alias john="$JOHN_HOME/run/john"
alias zip2john="$JOHN_HOME/run/zip2john"
```



## References

* [John the Ripper](https://github.com/openwall/john)

Egon Teiniker, 2025-2026, GPL v3.0*