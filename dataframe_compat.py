import pandas as pd

def ensure_columns(frame, columns):
    out = frame.copy()
    for column in columns:
        if column not in out.columns:
            out[column] = pd.NA
    return out
