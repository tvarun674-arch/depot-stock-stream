import os, json, sqlite3, zipfile
from pathlib import Path
import pandas as pd
import numpy as np

root = Path(os.getenv("DATA_DIR", "."))
db = sqlite3.connect("work.sqlite")


def save(df, name):
    df.to_sql(name, db, index=False, if_exists="replace", chunksize=5000)


def sql(query):
    return pd.read_sql_query(query, db)


def publish(frame):
    assert len(frame) and not frame.isna().any().any()
    save(frame, "report")
    Path("report.tmp").write_text(frame.to_json(orient="records", double_precision=3))
    Path("report.tmp").replace("report.json")
    print(frame.shape, frame.head(2))


with zipfile.ZipFile(root / "m5.zip") as z:
    raw = pd.read_csv(z.open("sales_train_evaluation.csv"))
days = raw.filter(regex="^d_")

# Replay daily demand against simulated openings and delayed receipts.
demand = days.iloc[:, -90:].groupby([raw.store_id, raw.dept_id]).sum()
events = []
for (store, dept), series in demand.iterrows():
    stock = int(series.iloc[:7].mean() * 4)
    pending = {}
    for day, qty in enumerate(series.iloc[7:], 7):
        incoming = pending.pop(day, 0)
        shortage = max(0, qty - stock - incoming)
        stock = max(0, stock + incoming - qty)
        pace = series.iloc[day - 7 : day].mean()
        order = max(0, round(5 * pace) - stock - sum(pending.values()))
        pending[day + 3] = order
        events.append([store, dept, day - 6, qty, incoming, stock, shortage, order])
save(
    pd.DataFrame(
        events, columns="store dept day demand received stock lost ordered".split()
    ),
    "events",
)
publish(
    sql(
        """select store,dept,stock,lost,ordered,demand,received from events where day=83"""
    )
)
