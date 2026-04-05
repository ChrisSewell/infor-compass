# Setup guide — infor-compass

## Java (11+)

Install a JDK (not only a JRE). [Eclipse Temurin](https://adoptium.net/) is a common choice.

**Windows (PowerShell)** — verify:

```powershell
java -version
echo $env:JAVA_HOME
```

**macOS / Linux** — verify:

```bash
java -version
echo "$JAVA_HOME"
```

Set `JAVA_HOME` to the JDK install root if it is not set automatically.

## Infor Compass JDBC driver and credentials

1. Obtain the **Compass JDBC JAR** and documentation from Infor.
2. In ION API Gateway, create a **backend service** application with **Data Fabric / JDBC** access and download the `.ionapi` file.
3. Rename the file to exactly: **`Infor Compass JDBC Driver.ionapi`**
4. Place the **JAR** and that **`.ionapi`** in the **same directory** (see `drivers/README.md`). Example path:

   `drivers/infor-compass-jdbc-2025.06.05/`

This matches how the driver resolves credentials next to the JAR. You may also keep a copy under `credentials/` for code paths that load REST settings from there; those files must never be committed (see `docs/SECURITY_NOTICE.md`).

## Python

```bash
python3 -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Configuration

Connection settings are loaded from the **`.ionapi`** JSON (and optional environment overrides in `src/utils/config.py`). There is no required `config/config.json` in this project.

## Verification

```bash
python query_tool.py --test
```

This checks Java, driver discovery, and connectivity.

## Troubleshooting

### Java not found

Install a JDK, ensure `java` is on `PATH`, and set `JAVA_HOME`.

### Restricted-method / native-access warnings (JPype)

The JDBC connector sets `JAVA_TOOL_OPTIONS` to include `--enable-native-access=ALL-UNNAMED` where needed for current JPype/Java combinations. If you still see JVM warnings, update JPype/JayDeBeApi and Java to supported combinations.

### Invalid credential file

- Filename must be exactly `Infor Compass JDBC Driver.ionapi` for JDBC.
- Use a JDBC/Data Fabric–type application, not a generic API credential meant for other flows.

### Connection failed

Confirm VPN/network access to Infor endpoints, clock skew, and that the service account has Data Fabric query permission.

## Next steps

See the root `README.md`.
