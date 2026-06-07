from __future__ import annotations

from pathlib import Path

import click

from psgc_aux_data_repository import __version__
from psgc_aux_data_repository.parser import _export, parse_all, parse_release


@click.group()
@click.version_option(__version__)
def cli():
    pass


@cli.command()
@click.option(
    "--input",
    "-i",
    "input_path",
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help="Input directory (containing PSGC release subdirectories) or a single release directory",
)
@click.option(
    "--output",
    "-o",
    type=click.Path(file_okay=False, path_type=Path),
    default=".",
    help="Output directory (default: current directory)",
)
@click.option(
    "--all", "all_dates", is_flag=True, help="Parse all releases in the input directory"
)
def parse(input_path: Path, output: Path, all_dates: bool):
    input_path = input_path.resolve()
    output_path = output.resolve()

    if all_dates:
        dates = parse_all(input_path, output_path)
        click.echo(f"Parsed {len(dates)} releases: {', '.join(dates)}")
    else:
        records = parse_release(input_path)
        date = input_path.name
        out_dir = output_path / date
        _export(records, out_dir)
        click.echo(f"Parsed {len(records)} records from {date}")
