"""Example usage of TRAFFIX system."""

import asyncio
from datetime import datetime, timedelta

from workflows.graph import create_workflow
from data.db_connection import initialize_database, close_database
from evaluation import RAGASEvaluator


async def example_quick_report():
    """Example: Generate a quick daily digest."""
    print("=" * 60)
    print("Example 1: Quick Mode Report")
    print("=" * 60)
    
    # Initialize
    await initialize_database()
    workflow = create_workflow()
    
    # Run analysis
    result = await workflow.run(
        query="Why was traffic worse on I-395 yesterday evening?",
        mode="quick",
        region="Virginia"
    )
    
    # Display report
    report = result.get("final_report") or result.get("generated_report", {})
    
    print(f"\nTitle: {report.get('title', 'N/A')}")
    print(f"\nSummary: {report.get('summary', 'N/A')}")
    print(f"\nContent:\n{report.get('content', 'N/A')}")
    
    if "key_insights" in report:
        print(f"\nKey Insights:")
        for insight in report["key_insights"]:
            print(f"  • {insight}")
            
    print("\n" + "=" * 60)


async def example_deep_report():
    """Example: Generate a comprehensive deep analysis."""
    print("=" * 60)
    print("Example 2: Deep Mode Report")
    print("=" * 60)
    
    workflow = create_workflow()
    
    # Define time range (last 7 days)
    end_time = datetime.now()
    start_time = end_time - timedelta(days=7)
    
    # Run analysis
    result = await workflow.run(
        query="Analyze I-395 congestion patterns and identify main contributing factors",
        mode="deep",
        region="Virginia",
        time_range={"start": start_time, "end": end_time}
    )
    
    # Display report
    report = result.get("final_report") or result.get("edited_report", {})
    
    print(f"\nTitle: {report.get('title', 'N/A')}")
    print(f"\nExecutive Summary: {report.get('executive_summary', 'N/A')}")
    
    if "sections" in report:
        print("\nReport Sections:")
        for section_name, section_content in report["sections"].items():
            print(f"\n## {section_name}")
            print(section_content[:500] + "..." if len(section_content) > 500 else section_content)
            
    # Display evaluation metrics
    if "evaluation_metrics" in result:
        metrics = result["evaluation_metrics"]
        print("\n" + "=" * 60)
        print("Quality Metrics:")
        print("=" * 60)
        print(f"Overall Score: {metrics.get('overall_score', 0):.2%}")
        
        if "metrics" in metrics:
            print("\nDetailed Scores:")
            for metric_name, score in metrics["metrics"].items():
                print(f"  {metric_name}: {score:.2%}")
                
    print("\n" + "=" * 60)


async def example_dc_analysis():
    """Example: Analyze District of Columbia traffic."""
    print("=" * 60)
    print("Example 3: DC Region Analysis")
    print("=" * 60)
    
    workflow = create_workflow()
    
    result = await workflow.run(
        query="What were the main traffic challenges in DC today?",
        mode="quick",
        region="District of Columbia"
    )
    
    report = result.get("final_report") or result.get("generated_report", {})
    
    print(f"\nRegion: {result.get('region', 'N/A')}")
    print(f"\nReport:\n{report.get('content', 'N/A')}")
    
    print("\n" + "=" * 60)


async def example_custom_time_range():
    """Example: Analyze specific time range."""
    print("=" * 60)
    print("Example 4: Custom Time Range Analysis")
    print("=" * 60)
    
    workflow = create_workflow()
    
    # Yesterday evening rush hour (4-7 PM)
    yesterday = datetime.now() - timedelta(days=1)
    start_time = yesterday.replace(hour=16, minute=0, second=0, microsecond=0)
    end_time = yesterday.replace(hour=19, minute=0, second=0, microsecond=0)
    
    result = await workflow.run(
        query="What caused delays during rush hour?",
        mode="quick",
        region="Virginia",
        time_range={"start": start_time, "end": end_time}
    )
    
    report = result.get("final_report") or result.get("generated_report", {})
    
    print(f"\nTime Range: {start_time.strftime('%Y-%m-%d %H:%M')} to {end_time.strftime('%Y-%m-%d %H:%M')}")
    print(f"\nAnalysis:\n{report.get('content', 'N/A')}")
    
    print("\n" + "=" * 60)


async def example_evaluation():
    """Example: Evaluate report quality with RAGAS."""
    print("=" * 60)
    print("Example 5: Report Quality Evaluation")
    print("=" * 60)
    
    # Generate a report
    workflow = create_workflow()
    result = await workflow.run(
        query="Explain recent traffic patterns in Virginia",
        mode="quick",
        region="Virginia"
    )
    
    # Evaluate with RAGAS
    evaluator = RAGASEvaluator()
    scores = evaluator.evaluate_workflow_result(result)
    
    print("\nEvaluation Results:")
    print("-" * 60)
    
    for metric, score in scores.items():
        if metric not in ["workflow_mode", "workflow_region", "evaluation_timestamp"]:
            if isinstance(score, float):
                print(f"{metric}: {score:.2%}")
            else:
                print(f"{metric}: {score}")
                
    print("\n" + "=" * 60)


async def example_batch_evaluation():
    """Example: Batch evaluation of multiple reports."""
    print("=" * 60)
    print("Example 6: Batch Evaluation")
    print("=" * 60)
    
    from evaluation.ragas_eval import EXAMPLE_TEST_CASES
    
    evaluator = RAGASEvaluator()
    
    # Evaluate example test cases
    print(f"\nEvaluating {len(EXAMPLE_TEST_CASES)} test cases...")
    results_df = evaluator.evaluate_batch(EXAMPLE_TEST_CASES)
    
    print("\nResults Summary:")
    print(results_df.to_string())
    
    # Save results
    output_path = "evaluation_results.csv"
    evaluator.save_results(results_df, output_path)
    print(f"\nResults saved to: {output_path}")
    
    print("\n" + "=" * 60)


async def main():
    """Run all examples."""
    try:
        # Initialize database
        await initialize_database()
        
        # Run examples
        await example_quick_report()
        await example_deep_report()
        await example_dc_analysis()
        await example_custom_time_range()
        
        # Evaluation examples (require OpenAI API)
        # Uncomment to run:
        # await example_evaluation()
        # await example_batch_evaluation()
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # Cleanup
        await close_database()


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("TRAFFIX - Example Usage")
    print("=" * 60 + "\n")
    
    asyncio.run(main())
    
    print("\nAll examples completed!")

