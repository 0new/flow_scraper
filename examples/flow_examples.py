"""
Flow System Examples

Demonstrates how to use the composable Flow API for custom search strategies.
"""

import asyncio
from core.flow import Flow, FlowRegistry
from core.flow.searchers import GoogleSearcher, BingSearcher, MultiSearcher
from core.models import Person


# =============================================================================
# Basic Flow Examples
# =============================================================================


def example_github_flow():
    """
    GitHub-focused flow using Bing search.

    Use case: Find GitHub profiles and repositories
    """
    flow = (
        Flow("github")
        .search_with("bing", query_template="{name} site:github.com", max_results=10)
        .scrape_with(["github"])
        .validate_with(min_confidence=0.8)
    )

    return flow


def example_company_website_flow():
    """
    Company website flow using Google search.

    Use case: Find contact info on company websites
    """
    flow = (
        Flow("company")
        .search_with(
            "google",
            query_template='"{name}" "{company}" email contact',
            max_results=10,
        )
        .scrape_with(["company_website", "email_patterns"])
        .validate_with(min_confidence=0.6)
    )

    return flow


def example_aggressive_flow():
    """
    Aggressive multi-engine flow.

    Use case: Maximum coverage using all search engines
    """
    flow = (
        Flow("aggressive")
        .search_with(
            "multi", query_template='"{name}" "{company}" email', max_results=15
        )
        .scrape_with(["harvester", "github", "company_website"])
        .validate_with(min_confidence=0.5)
    )

    return flow


def example_twitter_flow():
    """
    Twitter-focused flow.

    Use case: Find Twitter/X handles
    """
    flow = (
        Flow("twitter")
        .search_with(
            "google", query_template='"{name}" "{company}" twitter', max_results=10
        )
        .scrape_with(["nitter"])
        .validate_with(min_confidence=0.7)
    )

    return flow


def example_email_only_flow():
    """
    Lightweight email-only flow.

    Use case: Quick email discovery without heavy scraping
    """
    flow = (
        Flow("email_only")
        .search_with(
            "google", query_template='"{name}" "{company}" email', max_results=5
        )
        .scrape_with(["email_patterns"])
        .validate_with(min_confidence=0.6)
    )

    return flow


# =============================================================================
# Advanced Flow Examples
def example_custom_searcher_flow():
    """
    Flow using custom searcher instance.

    Use case: Full control over searcher configuration
    """
    # Create custom Google searcher with specific API keys
    custom_google = GoogleSearcher(api_key="your-api-key", cse_id="your-cse-id")

    flow = (
        Flow("custom_google")
        .search_with(custom_google, query_template='"{name}" email', max_results=8)
        .scrape_with(["email_patterns"])
        .validate_with(min_confidence=0.7)
    )

    return flow


def example_multi_engine_custom():
    """
    Multi-engine flow with specific engines.

    Use case: Combine specific search engines
    """
    # Create multi-searcher with specific engines
    multi = MultiSearcher(engines=["google", "bing", "serpapi"])

    flow = (
        Flow("multi_custom")
        .search_with(multi, query_template='"{name}" "{company}"', max_results=20)
        .scrape_with(["harvester", "company_website"])
        .validate_with(min_confidence=0.6)
    )

    return flow


def example_no_validation_flow():
    """
    Flow without validation step.

    Use case: When you want all results regardless of confidence
    """
    flow = (
        Flow("no_validation")
        .search_with("google", query_template="{name} {company}")
        .scrape_with(["harvester"])
    )

    return flow


def example_search_only_flow():
    """
    Flow with only search step.

    Use case: Get URLs without scraping
    """
    flow = Flow("search_only").search_with(
        "bing", query_template="{name} site:linkedin.com", max_results=5
    )

    return flow


# =============================================================================
# Domain-Specific Flows
# =============================================================================


def example_recruiter_flow():
    """
    Optimized for recruiters looking for candidate contact info.
    """
    flow = (
        Flow("recruiter")
        .search_with(
            "google",
            query_template='"{name}" resume OR cv email contact',
            max_results=10,
        )
        .scrape_with(["email_patterns", "company_website"])
        .validate_with(min_confidence=0.6)
    )

    return flow


def example_sales_flow():
    """
    Optimized for sales teams prospecting.
    """
    flow = (
        Flow("sales")
        .search_with(
            "google",
            query_template='"{name}" "{company}" contact OR email',
            max_results=10,
        )
        .scrape_with(["company_website", "email_patterns"])
        .validate_with(min_confidence=0.7)
    )

    return flow


def example_researcher_flow():
    """
    Optimized for academic/professional research.
    """
    flow = (
        Flow("researcher")
        .search_with(
            "google", query_template='"{name}" site:edu OR site:org', max_results=10
        )
        .scrape_with(["harvester", "email_patterns"])
        .validate_with(min_confidence=0.5)
    )

    return flow


# =============================================================================
# Usage Examples
# =============================================================================


async def run_single_flow_example():
    """
    Example: Run a single flow for one person
    """
    # Create a person
    person = Person(
        linkedin_url="https://linkedin.com/in/johndoe",
        name="John Doe",
        company="Acme Corp",
        title="Software Engineer",
    )

    # Create and execute flow
    flow = example_github_flow()
    result = await flow.execute(person)

    print(f"Flow: {flow.name}")
    print(f"Emails found: {len(result.emails)}")
    print(f"Twitter handles found: {len(result.twitter_handles)}")
    print(f"Confidence: {result.confidence}")

    return result


async def run_with_orchestrator_example():
    """
    Example: Use flow with orchestrator
    """
    from core.orchestrator import Orchestrator

    # Initialize orchestrator
    orch = Orchestrator()
    await orch.initialize()

    # Create person
    person = Person(
        linkedin_url="https://linkedin.com/in/johndoe",
        name="John Doe",
        company="Acme Corp",
    )

    # Run with single flow
    flow = example_company_website_flow()
    result = await orch.run_with_flow(person, flow)

    print(f"Result: {result.is_successful()}")

    return result


async def run_multiple_flows_example():
    """
    Example: Run multiple flows and merge results
    """
    from core.orchestrator import Orchestrator

    # Initialize orchestrator
    orch = Orchestrator()
    await orch.initialize()

    # Create person
    person = Person(
        linkedin_url="https://linkedin.com/in/johndoe",
        name="John Doe",
        company="Acme Corp",
    )

    # Run multiple flows
    flows = [
        example_github_flow(),
        example_company_website_flow(),
        example_twitter_flow(),
    ]

    aggregated = await orch.run_with_flows(person, flows)

    print(f"Total emails: {len(aggregated.emails)}")
    print(f"Total Twitter handles: {len(aggregated.twitter_handles)}")
    print(f"Providers run: {aggregated.providers_run}")

    return aggregated


async def batch_processing_with_flow_example():
    """
    Example: Process batch of persons with a specific flow
    """
    from core.orchestrator import Orchestrator

    # Initialize orchestrator
    orch = Orchestrator()
    await orch.initialize()

    # Create persons
    persons = [
        Person(
            linkedin_url="https://linkedin.com/in/johndoe",
            name="John Doe",
            company="Acme Corp",
        ),
        Person(
            linkedin_url="https://linkedin.com/in/janedoe",
            name="Jane Doe",
            company="Tech Inc",
        ),
        Person(
            linkedin_url="https://linkedin.com/in/bobsmith",
            name="Bob Smith",
            company="StartupXYZ",
        ),
    ]

    # Process with specific flow
    flow = example_email_only_flow()
    results = await orch.process_batch_with_flow(persons, flow)

    print(f"Processed {len(results)} persons")
    successful = sum(1 for r in results if r.is_successful())
    print(f"Successful: {successful}/{len(results)}")

    return results


# =============================================================================
# Registry Usage Examples
# =============================================================================


def register_custom_flows_example():
    """
    Example: Register flows for later use
    """
    # Register flows
    FlowRegistry.register_flow("github", example_github_flow())
    FlowRegistry.register_flow("company", example_company_website_flow())
    FlowRegistry.register_flow("email_only", example_email_only_flow())

    # List registered flows
    flows = FlowRegistry.list_flows()
    print(f"Registered flows: {list(flows.keys())}")

    # Retrieve and use
    flow = FlowRegistry.get_flow("github")
    print(f"Retrieved flow: {flow.name}")


async def use_registered_flow_example():
    """
    Example: Use registered flow by name
    """
    from core.orchestrator import Orchestrator

    # Register default flows
    FlowRegistry.register_default_flows()

    # Initialize orchestrator
    orch = Orchestrator()
    await orch.initialize()

    # Create person
    person = Person(
        linkedin_url="https://linkedin.com/in/johndoe",
        name="John Doe",
        company="Acme Corp",
    )

    # Use flow by name
    result = await orch.run_with_flow(person, "github")  # Uses registered flow

    print(f"Used registered flow: github")
    print(f"Success: {result.is_successful()}")


# =============================================================================
# Flow Inspection Example
# =============================================================================


def inspect_flow_example():
    """
    Example: Inspect flow configuration
    """
    flow = example_aggressive_flow()

    # Get flow description
    description = flow.describe()

    print("Flow Description:")
    print(f"  Name: {description['name']}")
    print(f"  Searcher: {description['searcher']}")
    print(f"  Scrapers: {description['scrapers']}")
    print(f"  Min Confidence: {description['min_confidence']}")
    print(f"  Steps: {len(description['steps'])}")

    for i, step in enumerate(description["steps"], 1):
        print(f"  Step {i}: {step['type']} - {step['config']}")


# =============================================================================
# Main (for testing)
# =============================================================================


async def main():
    """
    Run all examples
    """
    print("=" * 80)
    print("Flow System Examples")
    print("=" * 80)

    # Inspect flow
    print("\n1. Inspect Flow Configuration")
    print("-" * 80)
    inspect_flow_example()

    # Registry example
    print("\n2. Register Custom Flows")
    print("-" * 80)
    register_custom_flows_example()

    # Note: Uncomment below to test actual execution
    # (requires valid API keys and network access)

    # print("\n3. Run Single Flow")
    # print("-" * 80)
    # await run_single_flow_example()

    # print("\n4. Run with Orchestrator")
    # print("-" * 80)
    # await run_with_orchestrator_example()

    print("\n" + "=" * 80)
    print("Examples completed!")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
