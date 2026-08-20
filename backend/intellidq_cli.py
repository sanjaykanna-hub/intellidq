#!/usr/bin/env python
import os
import sys
import argparse
import pandas as pd
from app.models.database_models import DatasetVersion, DatasetColumn
from app.services.file_validator import FileValidator
from app.services.quality_service import QualityService
from app.services.anomaly_service import AnomalyService
from app.services.recommendation_service import RecommendationService

def analyze_file(file_path: str):
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' does not exist.")
        sys.exit(1)

    filename = os.path.basename(file_path)
    ext = filename.split(".")[-1].lower()
    file_format = "csv" if ext == "csv" else "xlsx"

    print("=" * 60)
    print(f"  INTELLIDQ REPORT FOR: {filename}")
    print("=" * 60)

    # 1. Profile and Ingest
    print("\n[1/4] Ingesting and Profiling Structure...")
    try:
        row_count, column_count, columns_meta = FileValidator.parse_and_profile_file(
            file_path, file_format
        )
    except Exception as e:
        print(f"Ingestion failed: {e}")
        sys.exit(1)

    print(f"  - Rows:             {row_count:,}")
    print(f"  - Columns:          {column_count:,}")

    # Build local database model equivalents for service calls
    cols = [
        DatasetColumn(
            name=col["name"],
            position=col["position"],
            inferred_type=col["inferred_type"],
            null_count=col["null_count"],
            null_pct=col["null_pct"],
            unique_count=col["unique_count"],
            unique_pct=col["unique_pct"],
            stats=col["stats"]
        ) for col in columns_meta
    ]
    version = DatasetVersion(columns=cols, file_format=file_format, file_path=file_path)

    # 2. Run Quality Engine
    print("\n[2/4] Analyzing Data Quality...")
    df = QualityService.load_df(version)
    scores, issues, ml_meta = QualityService.analyze_quality(version, df)

    print(f"  - Overall Score:    {scores['overall_score']:.1f} / 100")
    print(f"  - Completeness:     {scores['completeness_score']:.1f}")
    print(f"  - Validity:         {scores['validity_score']:.1f}")
    print(f"  - Consistency:      {scores['consistency_score']:.1f}")
    print(f"  - Uniqueness:       {scores['uniqueness_score']:.1f}")
    print(f"  - Outlier Health:   {scores['distribution_health_score']:.1f}")
    print(f"  - ML Readiness:     {scores['ml_readiness_score']:.1f}")

    # 3. Run Anomaly Detection
    print("\n[3/4] Running Anomaly Detection...")
    anomaly_res = AnomalyService.detect_anomalies(version, df, algorithm="isolation_forest", contamination=0.05)
    print(f"  - Algorithm:        {anomaly_res['algorithm'].upper()}")
    print(f"  - Anomaly Count:    {anomaly_res['anomaly_count']:,} records")
    print(f"  - Anomaly Rate:     {anomaly_res['anomaly_pct'] * 100:.2f}%")

    # 4. Generate Recommendations
    print("\n[4/4] Generating Recommendations...")
    recs = RecommendationService.generate_recommendations(0, issues, anomaly_res, [])

    print("\n" + "=" * 60)
    print("  DETECTED ISSUES & RECOMMENDATIONS")
    print("=" * 60)

    if not issues:
        print("  [OK] No quality issues detected! The dataset is healthy.")
    else:
        for idx, issue in enumerate(issues):
            col_name = issue["column_name"] if issue["column_name"] else "Global"
            print(f"\n  {idx + 1}. [{issue['severity']}] {issue['title']} (Column: {col_name})")
            print(f"     Description: {issue['description']}")
            
            # Find matching recommendation
            rec = next((r for r in recs if r["issue_type"] == issue["issue_type"]), None)
            if rec:
                print(f"     Recommended Action: {rec['action']}")
                print(f"     Reason: {rec['reason']}")

    print("\n" + "=" * 60)
    print("  ML READINESS CHECKS")
    print("=" * 60)
    for check in ml_meta["checks"]:
        status = "PASSED" if check["passed"] else "FAILED"
        print(f"  [{status}] {check['title']}: {check['description']}")
    print("=" * 60)

def main():
    parser = argparse.ArgumentParser(description="IntelliDQ CLI — Terminal Data Quality Analyzer")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze", help="Profile and check dataset quality")
    analyze_parser.add_argument("file_path", help="Path to the CSV or XLSX dataset file")

    args = parser.parse_args()
    if args.command == "analyze":
        analyze_file(args.file_path)

if __name__ == "__main__":
    main()
