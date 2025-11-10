"""
TRAFFIX - Main Entry Point

Simple CLI interface for running TRAFFIX analyses.
"""

import asyncio
import argparse
import sys
from datetime import datetime, timedelta

from workflows.graph import create_workflow
from data.db_connection import initialize_database, close_database
from evaluation import RAGASEvaluator
from utils.logger import setup_logger


async def run_analysis(args):
    """Run traffic analysis with provided arguments."""
    # Setup logger
    logger = setup_logger(level=args.log_level)
    logger.info("Starting TRAFFIX analysis")
    
    # Initialize database
    await initialize_database()
    
    # Create workflow
    workflow = create_workflow()
    
    # Parse time range if provided
    time_range = None
    if args.start_time and args.end_time:
        time_range = {
            "start": datetime.fromisoformat(args.start_time),
            "end": datetime.fromisoformat(args.end_time)
        }
    elif args.days_back:
        end_time = datetime.now()
        start_time = end_time - timedelta(days=args.days_back)
        time_range = {"start": start_time, "end": end_time}
    
    # Run workflow
    logger.info(f"Query: {args.query}")
    logger.info(f"Mode: {args.mode}, Region: {args.region}")
    
    result = await workflow.run(
        query=args.query,
        mode=args.mode,
        region=args.region,
        time_range=time_range
    )
    
    # Extract report
    report = result.get("final_report") or result.get("edited_report") or result.get("generated_report", {})
    
    # Display results
    print("\n" + "=" * 80)
    print(f"TRAFFIX REPORT - {args.region}")
    print("=" * 80)
    print(f"\nTitle: {report.get('title', 'Traffic Analysis')}")
    
    if "summary" in report:
        print(f"\nSummary: {report['summary']}")
    
    print(f"\n{report.get('content', 'No content available')}")
    
    if "key_insights" in report and report["key_insights"]:
        print("\n" + "-" * 80)
        print("KEY INSIGHTS:")
        for i, insight in enumerate(report["key_insights"], 1):
            print(f"{i}. {insight}")
    
    if "recommendations" in report and report["recommendations"]:
        print("\n" + "-" * 80)
        print("RECOMMENDATIONS:")
        for i, rec in enumerate(report["recommendations"], 1):
            print(f"{i}. {rec}")
    
    # Show metrics if available
    if "evaluation_metrics" in result and args.show_metrics:
        metrics = result["evaluation_metrics"]
        print("\n" + "-" * 80)
        print("QUALITY METRICS:")
        
        overall = metrics.get("overall_score", 0)
        print(f"Overall Score: {overall:.2%}")
        
        if "metrics" in metrics:
            for metric_name, score in metrics["metrics"].items():
                print(f"  {metric_name.replace('_', ' ').title()}: {score:.2%}")
    
    # Save to file if requested
    if args.output:
        with open(args.output, "w") as f:
            f.write(f"TRAFFIX REPORT - {args.region}\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Query: {args.query}\n")
            f.write(f"Mode: {args.mode}\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n\n")
            f.write(f"Title: {report.get('title', 'N/A')}\n\n")
            f.write(report.get('content', 'No content'))
        print(f"\n✓ Report saved to: {args.output}")
    
    print("\n" + "=" * 80 + "\n")
    
    # Cleanup
    await close_database()


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="TRAFFIX - Traffic Insight Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Quick morning brief
  python main.py -q "What are today's traffic issues?" -r Virginia

  # Deep analysis
  python main.py -q "Analyze I-395 congestion" -m deep -r Virginia --days-back 7

  # DC analysis with metrics
  python main.py -q "DC traffic patterns" -r "District of Columbia" --show-metrics

  # Save report to file
  python main.py -q "Rush hour analysis" -o report.txt
        """
    )
    
    # Required arguments
    parser.add_argument(
        "-q", "--query",
        required=True,
        help="Traffic analysis query"
    )
    
    # Optional arguments
    parser.add_argument(
        "-m", "--mode",
        choices=["quick", "deep", "pdf_reader"],
        default="quick",
        help="Report mode (default: quick)"
    )
    
    parser.add_argument(
        "-r", "--region",
        choices=["Virginia", "District of Columbia"],
        default="Virginia",
        help="Region to analyze (default: Virginia)"
    )
    
    parser.add_argument(
        "--days-back",
        type=int,
        help="Number of days back to analyze"
    )
    
    parser.add_argument(
        "--start-time",
        help="Start time (ISO format: YYYY-MM-DD HH:MM:SS)"
    )
    
    parser.add_argument(
        "--end-time",
        help="End time (ISO format: YYYY-MM-DD HH:MM:SS)"
    )
    
    parser.add_argument(
        "-o", "--output",
        help="Save report to file"
    )
    
    parser.add_argument(
        "--show-metrics",
        action="store_true",
        help="Show quality metrics (for deep mode)"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level (default: INFO)"
    )
    
    args = parser.parse_args()
    
    # Run analysis
    try:
        asyncio.run(run_analysis(args))
    except KeyboardInterrupt:
        print("\n\nAnalysis interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

