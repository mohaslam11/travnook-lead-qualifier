"""
main.py
-------
TravNook AI Lead Qualification System
Entry point — orchestrates CSV loading, AI analysis, 
terminal display, and Google Sheets export.
"""

import pandas as pd
import sys
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich.text import Text
from rich import box
from rich.rule import Rule
from rich.columns import Columns

from ai_analyzer import analyze_lead
from sheets_handler import save_to_sheets

console = Console()


# ── Visual helpers ─────────────────────────────────────────

def score_color(score: int) -> str:
    """Return a rich color string based on the lead score."""
    if score >= 80:
        return "bold green"
    elif score >= 50:
        return "bold yellow"
    else:
        return "bold red"


def priority_badge(priority: str) -> str:
    """Return a formatted priority badge with emoji."""
    badges = {
        "Hot":  "🔥 [bold red]HOT[/bold red]",
        "Warm": "☀️  [bold yellow]WARM[/bold yellow]",
        "Cold": "❄️  [bold blue]COLD[/bold blue]",
    }
    return badges.get(priority, "❓ UNKNOWN")


def print_banner():
    """Print the TravNook startup banner."""
    banner_text = Text()
    banner_text.append("TravNook", style="bold white")
    banner_text.append(" — AI Lead Qualification System\n", style="white")
    banner_text.append("Powered by Groq AI (Llama 3.3-70b)", style="dim white")

    console.print(Panel(
        banner_text,
        style="bold on navy_blue",
        border_style="bright_blue",
        padding=(1, 4),
    ))
    console.print()


def print_lead_result(lead: dict, result: dict, index: int, total: int):
    """
    Print a rich panel showing the full analysis for a single lead.
    
    Args:
        lead: Original lead data from CSV
        result: AI analysis result dictionary
        index: Current lead number (1-based)
        total: Total number of leads
    """
    score = result.get("lead_score", 0)
    priority = result.get("priority", "Cold")
    color = score_color(score)

    # Build the panel content
    lines = []
    lines.append(f"[bold white]{lead.get('Name', 'Unknown')}[/bold white]  "
                 f"[dim]•[/dim]  [cyan]{lead.get('Company Name', 'Unknown')}[/cyan]  "
                 f"[dim]•[/dim]  [italic dim]{lead.get('Job Title', '')}[/italic dim]")
    lines.append("")
    lines.append(f"  Score    [{color}]{score}/100[/{color}]    {priority_badge(priority)}")
    lines.append(f"  Industry   [white]{result.get('industry', 'N/A')}[/white]")
    lines.append(f"  Need       [white]{result.get('business_need', 'N/A')}[/white]")
    lines.append(f"  Action     [green]{result.get('recommended_action', 'N/A')}[/green]")
    lines.append("")
    lines.append(f"  [italic dim]{result.get('reasoning', '')}[/italic dim]")

    content = "\n".join(lines)

    # Choose panel border color based on priority
    border_colors = {"Hot": "red", "Warm": "yellow", "Cold": "blue"}
    border = border_colors.get(priority, "white")

    console.print(Panel(
        content,
        title=f"[dim]Lead {index}/{total}[/dim]",
        border_style=border,
        padding=(0, 2),
    ))


def print_summary_table(leads: list, results: list):
    """
    Print a sorted summary table of all processed leads.
    
    Args:
        leads: List of original lead dictionaries
        results: List of AI result dictionaries
    """
    console.print()
    console.rule("[bold white]FULL RESULTS SUMMARY[/bold white]", style="bright_blue")
    console.print()

    table = Table(
        box=box.ROUNDED,
        header_style="bold white on dark_blue",
        border_style="bright_blue",
        show_lines=True,
        expand=True,
    )

    table.add_column("Name", style="bold white", no_wrap=True, min_width=18)
    table.add_column("Company", style="cyan", min_width=20)
    table.add_column("Score", justify="center", min_width=7)
    table.add_column("Priority", justify="center", min_width=8)
    table.add_column("Industry", style="dim white", min_width=15)
    table.add_column("Recommended Action", min_width=35)

    # Sort by score descending
    combined = list(zip(leads, results))
    combined.sort(key=lambda x: x[1].get("lead_score", 0), reverse=True)

    for lead, result in combined:
        score = result.get("lead_score", 0)
        priority = result.get("priority", "Cold")
        color = score_color(score)

        priority_display = {
            "Hot":  "🔥 Hot",
            "Warm": "☀️  Warm",
            "Cold": "❄️  Cold",
        }.get(priority, priority)

        table.add_row(
            lead.get("Name", ""),
            lead.get("Company Name", ""),
            f"[{color}]{score}[/{color}]",
            priority_display,
            result.get("industry", ""),
            result.get("recommended_action", ""),
        )

    console.print(table)


def print_stats(results: list):
    """
    Print final statistics panel showing lead breakdown.
    
    Args:
        results: List of AI result dictionaries
    """
    total = len(results)
    hot   = sum(1 for r in results if r.get("priority") == "Hot")
    warm  = sum(1 for r in results if r.get("priority") == "Warm")
    cold  = sum(1 for r in results if r.get("priority") == "Cold")
    avg_score = sum(r.get("lead_score", 0) for r in results) // total if total else 0

    stats_text = (
        f"  [bold white]Total Leads[/bold white]   {total}\n"
        f"  [bold red]🔥 Hot[/bold red]          {hot}\n"
        f"  [bold yellow]☀️  Warm[/bold yellow]         {warm}\n"
        f"  [bold blue]❄️  Cold[/bold blue]         {cold}\n"
        f"  [bold green]Avg Score[/bold green]      {avg_score}/100"
    )

    console.print()
    console.print(Panel(
        stats_text,
        title="[bold white]LEAD STATS[/bold white]",
        border_style="bright_blue",
        padding=(1, 4),
    ))


def load_leads(filepath: str) -> list:
    """
    Load leads from a CSV file using pandas.
    
    Args:
        filepath: Path to the CSV file
        
    Returns:
        List of lead dictionaries
        
    Raises:
        SystemExit: If file not found or CSV is empty
    """
    try:
        df = pd.read_csv(filepath)
    except FileNotFoundError:
        console.print(f"[bold red]ERROR:[/bold red] leads.csv not found at '{filepath}'")
        console.print("Make sure leads.csv is in the same folder as main.py")
        sys.exit(1)

    if df.empty:
        console.print("[bold red]ERROR:[/bold red] leads.csv is empty. Add some leads and try again.")
        sys.exit(1)

    # Strip whitespace from all string fields
    df = df.map(lambda x: x.strip() if isinstance(x, str) else x)
    return df.to_dict(orient="records")


# ── Main ───────────────────────────────────────────────────

def main():
    """Main entry point — runs the full lead qualification pipeline."""
    
    print_banner()

    # Load CSV
    leads = load_leads("leads.csv")
    total = len(leads)
    console.print(f"[green]✓[/green] Loaded [bold]{total}[/bold] leads from leads.csv\n")

    results = []

    # Process each lead with a progress bar
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=40),
        TextColumn("[bold]{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("[cyan]Analyzing leads...", total=total)

        for i, lead in enumerate(leads, start=1):
            # Update progress bar description with current lead name
            progress.update(
                task,
                description=f"[cyan]Analyzing [white]{lead.get('Name', '?')}[/white]..."
            )

            result = analyze_lead(lead)
            results.append(result)

            # Temporarily stop progress to print lead panel cleanly
            progress.stop()
            print_lead_result(lead, result, i, total)
            progress.start()

            progress.advance(task)

    # Print summary table
    print_summary_table(leads, results)

    # Print stats
    print_stats(results)

    # Save to Google Sheets
    console.print()
    console.print("[dim]Saving results to Google Sheets...[/dim]")

    try:
        sheet_url = save_to_sheets(leads, results)
        console.print(Panel(
            f"[bold green]✓ Results saved successfully![/bold green]\n\n"
            f"[white]View your sheet:[/white]\n[link={sheet_url}][cyan]{sheet_url}[/cyan][/link]",
            title="[bold white]GOOGLE SHEETS[/bold white]",
            border_style="green",
            padding=(1, 4),
        ))
    except FileNotFoundError as e:
        console.print(Panel(
            f"[yellow]⚠ Google Sheets skipped:[/yellow]\n{str(e)}\n\n"
            "[dim]Results were analyzed successfully above.\n"
            "Set up credentials.json to enable Sheets export.[/dim]",
            border_style="yellow",
            padding=(1, 2),
        ))
    except Exception as e:
        console.print(Panel(
            f"[red]✗ Google Sheets error:[/red] {str(e)}\n\n"
            "[dim]All lead analysis completed successfully above.[/dim]",
            border_style="red",
            padding=(1, 2),
        ))

    console.print()
    console.print(Rule("[dim]TravNook AI Lead Qualifier — Complete[/dim]", style="bright_blue"))
    console.print()


if __name__ == "__main__":
    main()
