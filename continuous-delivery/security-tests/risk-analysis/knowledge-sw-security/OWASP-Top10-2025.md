# OWASP Top 10 - 2025

The [OWASP Top 10](https://top10.owasp.org/2025/) is a standard awareness
document for developers and web application security. It represents a broad
consensus about the most critical security risks to web applications.

The 2025 edition is the 8th installment of the list. It is "data-informed,
but not blindly data-driven": eight categories are derived from testing
data, two are chosen from a community survey.

## Top 10 - 2025

* **A01:2025 - Broken Access Control**\
    Access control enforces policy such that users cannot act outside of
    their intended permissions. Failures typically lead to unauthorized
    information disclosure, modification, or destruction of data, or to
    performing a business function outside the user's limits. Typical
    examples are insecure direct object references (IDOR), missing access
    control for APIs, tampering with JWTs or cookies, and CORS
    misconfiguration. Server-Side Request Forgery (SSRF) is now part of this
    category.

* **A02:2025 - Security Misconfiguration**\
    A system, application, or cloud service is set up incorrectly from a
    security perspective, creating vulnerabilities. Examples are missing
    security hardening, unnecessary features that are enabled, default
    accounts that are still active, error messages revealing stack traces,
    and missing security headers.

* **A03:2025 - Software Supply Chain Failures**\
    Breakdowns or other compromises in the process of building, distributing,
    or updating software. They are often caused by vulnerabilities or
    malicious changes in third-party code, tools, or dependencies. Risks
    include untracked transitive dependencies, outdated components, weak
    change management, and a CI/CD pipeline that is less secure than the
    systems it builds.

* **A04:2025 - Cryptographic Failures**\
    All data in transit should be encrypted at the transport layer, and data
    that needs protection at rest must be identified and encrypted. Failures
    include weak or deprecated algorithms, poor key management, hard-coded
    keys, missing certificate validation, and passwords used as keys without
    a key derivation function.

* **A05:2025 - Injection**\
    An application flaw that allows untrusted user input to be sent to an
    interpreter, which then executes parts of that input as commands.
    Common forms are SQL, NoSQL, OS command, ORM, LDAP, and Expression
    Language (EL) or OGNL injection. Prompt injection in LLM applications is
    covered by the separate OWASP Top 10 for LLM Applications.

* **A06:2025 - Insecure Design**\
    A broad category representing different weaknesses, expressed as
    "missing or ineffective control design". A secure design can still have
    implementation defects, but an insecure design cannot be fixed by a
    perfect implementation. Secure design is built on requirements and
    resource management, secure design practices, and a secure development
    lifecycle.

* **A07:2025 - Authentication Failures**\
    An attacker is able to trick a system into recognizing an invalid or
    incorrect user as legitimate. Examples are credential stuffing, password
    spraying and brute force attacks, default or breached passwords, missing
    or weak multi-factor authentication, session IDs exposed in URLs, and
    sessions that are not invalidated on logout.

* **A08:2025 - Software or Data Integrity Failures**\
    Code and infrastructure that does not protect against invalid or
    untrusted code or data being treated as trusted and valid. Examples are
    plugins, libraries, or CDNs from untrusted sources, insecure CI/CD
    pipelines, auto-updates without integrity verification, and insecure
    deserialization.

* **A09:2025 - Security Logging and Alerting Failures**\
    Without logging and monitoring, attacks and breaches cannot be detected,
    and without alerting it is very difficult to respond quickly and
    effectively during a security incident. Failures include missing audit
    logs for auditable events such as logins, unprotected log integrity,
    sensitive data written to logs, and missing alert thresholds or response
    playbooks.

* **A10:2025 - Mishandling of Exceptional Conditions**\
    Programs fail to prevent, detect, and respond to unusual and
    unpredictable situations, which can lead to crashes, unexpected
    behavior, and vulnerabilities. Examples are failing open instead of
    failing closed, incomplete rollback of transactions, and missing rate
    limits or resource quotas.

## Changes Compared to 2021

* **New:** A03:2025 Software Supply Chain Failures expands
    A06:2021 Vulnerable and Outdated Components to the whole process of
    building, distributing, and updating software.
    A10:2025 Mishandling of Exceptional Conditions is a new category.

* **Merged:** A10:2021 Server-Side Request Forgery (SSRF) is now part of
    A01:2025 Broken Access Control.

* **Moved:** Security Misconfiguration rose from #5 to #2. Cryptographic
    Failures (#2 to #4), Injection (#3 to #5), and Insecure Design (#4 to
    #6) moved down.

* **Renamed:** Identification and Authentication Failures became
    Authentication Failures, Software and Data Integrity Failures became
    Software or Data Integrity Failures, and Security Logging and Monitoring
    Failures became Security Logging and Alerting Failures.

## References

* [OWASP Top 10:2025](https://top10.owasp.org/2025/)
* [OWASP Top 10:2025 - Introduction](https://top10.owasp.org/2025/0x00_2025-Introduction/)
* [OWASP Top 10 - 2021](OWASP-Top10.md)

_Egon Teiniker, 2025-2026, GPL v3.0_
