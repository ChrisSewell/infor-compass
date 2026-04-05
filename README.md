# infor-compass

A Python CLI for running SQL against **Infor Data Lake / Data Fabric** (LN ERP tables) via the **Infor Compass JDBC** driver, with CSV export.

## Prerequisites

- Python 3.8+
- Java 11+ (JDK recommended)
- Infor **Data Fabric JDBC** access: the Compass JDBC JAR and a JDBC-type `.ionapi` credential file from Infor (not redistributed here)

## Quick start

```bash
git clone <your-repo-url>
cd infor-compass
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

1. Create a folder under `drivers/` (for example `drivers/infor-compass-jdbc-<version>/`) and place the **JAR** and **`Infor Compass JDBC Driver.ionapi`** there. See [drivers/README.md](drivers/README.md).
2. Optionally copy the same `.ionapi` into `credentials/` if you use the REST helper. See [credentials/README.md](credentials/README.md).
3. Verify setup:

```bash
python query_tool.py --test
```

## Usage

Write your own `.sql` files and pass them to the CLI:

```bash
python query_tool.py path/to/your_query.sql
python query_tool.py path/to/your_query.sql -o exports/results.csv
python query_tool.py path/to/your_query.sql --show --limit 20
```

```
usage: query_tool.py [-h] [-o OUTPUT] [--show] [--limit N] [--test] [sql_file]
```

Results are exported to `exports/` as CSV by default.

## Project layout

```
infor-compass/
├── query_tool.py           # CLI entrypoint
├── requirements.txt
├── LICENSE
├── src/
│   ├── datafabric/
│   │   ├── jdbc_connector.py   # JDBC connection via JayDeBeApi / JPype
│   │   └── rest_api_connector.py
│   └── utils/
│       ├── config.py           # Loads .ionapi credentials + env overrides
│       └── logger.py
├── credentials/            # Add your .ionapi here (not committed)
├── drivers/                # Add JAR + .ionapi here (not committed)
└── docs/
    ├── SETUP_GUIDE.md      # Java, driver, credentials, verification
    └── SECURITY_NOTICE.md  # What must never be committed
```

## Documentation

| Doc | Purpose |
|-----|---------|
| [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md) | Java, driver, credentials, verification |
| [docs/SECURITY_NOTICE.md](docs/SECURITY_NOTICE.md) | What must never be committed |

## License

MIT — see [LICENSE](LICENSE).
