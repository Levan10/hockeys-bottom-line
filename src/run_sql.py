"""Run each named query in sql/analysis.sql with DuckDB and save the result as CSV."""
import pathlib, re
import duckdb

HERE = pathlib.Path(__file__).resolve().parents[1]
con = duckdb.connect()
con.execute(f"CREATE VIEW games AS SELECT * FROM read_csv_auto('{HERE / 'data' / 'games_model.csv'}')")
text = (HERE / "sql" / "analysis.sql").read_text()
for name, q in re.findall(r"-- name: (\w+)\n(.*?;)", text, flags=re.S):
    df = con.execute(q).df()
    df.to_csv(HERE / "results" / f"sql_{name}.csv", index=False)
    print(f"\n{name}\n{df.to_string(index=False)}")
