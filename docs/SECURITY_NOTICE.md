# Security notice

This repository is intended to ship **example code and SQL only**. It must not contain tenant secrets, vendor binaries, or exports of live data.

## Keep out of the repository

Do not add or commit:

- `*.ionapi` ION / Data Fabric credential files  
- Infor Compass JDBC **`.jar`** files  
- `.env` or other files that hold passwords or tokens  
- `exports/`, ad-hoc CSV dumps, or spreadsheets with business data  
- Log files that might include connection strings or query text  

The working copy you clone should stay clean: use `credentials/` and `drivers/` only for files you create locally (see those folders’ README files). Before every commit, run `git status` and confirm nothing sensitive is staged.

## `.gitignore`

Ignore rules help prevent mistakes; they are not a substitute for keeping secrets and binaries out of the tree. If you add a new file type that could hold credentials, treat it like source code: review it before committing.

## Distribution

The Infor Compass JDBC driver and your tenant credentials must be obtained and managed under your agreement with Infor.
