# JDBC driver directory

The Infor Compass JDBC driver is **not** included in this repository (licensing and distribution restrictions).

## What to add locally

1. Download the **Infor Compass JDBC** package from Infor for your environment.
2. Create a versioned subfolder under `drivers/` on your machine (it is not part of the clone), for example:
   - `drivers/infor-compass-jdbc-2025.06.05/`
3. In that folder, place:
   - The driver **`.jar`**
   - A JDBC-type **`Infor Compass JDBC Driver.ionapi`** file (exact name required by the driver)

The JDBC bridge passes this directory to the driver so it can find the `.ionapi` next to the JAR.

## Verify

After installing Java 11+ and copying the files above:

```bash
python query_tool.py --test
```

See `docs/SETUP_GUIDE.md` for full setup.
