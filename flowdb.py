"""Stub of the flow database."""
import os
import records


def connect(d):
    return records.connect(os.path.join(d, "records.sqlite"))


def get(c, item):
    return {"item": item, "iter": 1, "facts": {}}
