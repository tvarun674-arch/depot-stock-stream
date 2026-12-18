# Databricks notebook source
dbutils.widgets.text("source", "")
dbutils.widgets.text("destination", "")
source = dbutils.widgets.get("source")
target = dbutils.widgets.get("destination")
assert source and target and source != target
df = spark.read.option("multiLine", "true").json(source)
keys = ["store", "dept"]
assert df.count() > 0 and df.count() == df.dropDuplicates(keys).count()
assert df.na.drop().count() == df.count()
df.createOrReplaceTempView("snapshot")
spark.sql(
    "select store,sum(stock) stock,sum(lost) lost from snapshot group by store"
).write.format("delta").mode("errorifexists").save(target)
