# Credentials directory

The published repository contains **only this README**. Add your own **local** ION / Data Fabric credential files here (for example `*.ionapi`) when you run the tooling.

- Do **not** commit credential files. Review `git status` before every commit (`docs/SECURITY_NOTICE.md`).
- For JDBC, the driver expects `Infor Compass JDBC Driver.ionapi` **in the same directory as the JAR** (see `drivers/README.md`). You can still keep a copy here for REST-related code paths that load from `credentials/`.

Rotate keys according to your organization’s policy.
