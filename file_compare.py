from datetime import datetime
import os
import pandas as pd
import numpy as np
import sys


def Data_comapre(file1, file2, unique_key, ignore_key):

    import pandas as pd
    import numpy as np
    import os
    from datetime import datetime
    

    data1 = pd.read_csv(file1)
    data2 = pd.read_csv(file2)

    if data1.empty or data2.empty:
        raise ValueError("One or both files are empty.")

    def normalize_to_list(value):
        if value is None or value == "":
            return []

        if isinstance(value, str):
            value = value.split("|")

        if isinstance(value, list):
            cleaned = []
            for v in value:
                if v is not None:
                    v = str(v).strip()
                    if v != "":
                        cleaned.append(v)
            return cleaned

        v = str(value).strip()
        return [v] if v != "" else []

    unique_key = normalize_to_list(unique_key)
    ignore_key = normalize_to_list(ignore_key)

    # FIX: actually apply drop
    data1 = data1.drop(columns=[c for c in ignore_key if c in data1.columns], errors="ignore")
    data2 = data2.drop(columns=[c for c in ignore_key if c in data2.columns], errors="ignore")

    # =========================
    # KEY-BASED COMPARISON
    # =========================
    if len(unique_key) > 0:

        for key in unique_key:
            if key not in data1.columns or key not in data2.columns:
                raise ValueError(f"Key '{key}' missing in one of the files")

        # composite key
        data1["_key"] = data1[unique_key].astype(str).agg("|".join, axis=1)
        data2["_key"] = data2[unique_key].astype(str).agg("|".join, axis=1)

        merged = data1.merge(
            data2,
            on="_key",
            how="outer",
            suffixes=("_file1", "_file2"),
            indicator=True
        )
        # -----------------------------
        # REPORT LOGIC
        # -----------------------------

        matched = len(merged[merged["_merge"] == "both"])
        missing = len(merged[merged["_merge"] == "left_only"])
        extra = len(merged[merged["_merge"] == "right_only"])

        total = matched + missing + extra

        mismatch = total - matched

        match_percentage = (matched / total * 100) if total > 0 else 0

        report = {
            "matched_count": matched,
            "mismatch_count": mismatch,
            "missing_rows": missing,
            "extra_rows": extra,
            "match_percentage": round(match_percentage, 2)
        }

        return merged, report

    # =========================
    # ROW-BASED COMPARISON
    # =========================
    else:

        data1 = data1.reset_index(drop=True)
        data2 = data2.reset_index(drop=True)

        max_len = max(len(data1), len(data2))

        data1 = data1.reindex(range(max_len))
        data2 = data2.reindex(range(max_len))

        comparison = data1.compare(data2)

        return comparison
    



def generate_html_report(result, report, mode="KEY"):
    """
    Generate HTML report and save it in Results folder with timestamp.
    """

    # Create Results folder if not exists
    output_dir = "Results"
    os.makedirs(output_dir, exist_ok=True)

    # Timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    file_name = f"Summary_report_{timestamp}.html"
    file_path = os.path.join(output_dir, file_name)

    # Convert dataframe preview safely
    if isinstance(result, pd.DataFrame):
        table_html = result.head(50).to_html(index=False)
    else:
        table_html = "<p>No tabular data available</p>"

    # Build HTML content
    html_content = f"""
    <html>
    <head>
        <title>Comparison Report</title>
        <style>
            body {{
                font-family: Arial;
                margin: 20px;
            }}
            .summary {{
                background-color: #f2f2f2;
                padding: 15px;
                border-radius: 10px;
            }}
            table {{
                border-collapse: collapse;
                width: 100%;
            }}
            table, th, td {{
                border: 1px solid #ddd;
            }}
            th, td {{
                padding: 8px;
                text-align: left;
            }}
            th {{
                background-color: #4CAF50;
                color: white;
            }}
        </style>
    </head>
    <body>

        <h2>Data Comparison Report ({mode} MODE)</h2>

        <div class="summary">
            <h3>Summary</h3>
            <p><b>Matched Rows:</b> {report.get("matched_count", 0)}</p>
            <p><b>Mismatched Rows:</b> {report.get("mismatch_count", 0)}</p>
            <p><b>Missing Rows:</b> {report.get("missing_rows", 0)}</p>
            <p><b>Extra Rows:</b> {report.get("extra_rows", 0)}</p>
            <p><b>Match %:</b> {report.get("match_percentage", 0)}%</p>
        </div>

        <h3>Data Preview</h3>
        {table_html}

    </body>
    </html>
    """

    # Save file
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)

    print(f"\nHTML Report generated: {file_path}")

    return file_path


if __name__ == "__main__":

    result, report = Data_comapre(
        "before_customers.csv",
        "after_customers.csv",
        "Customer Id",
        ""
    )

    generate_html_report(result, report, mode="KEY")