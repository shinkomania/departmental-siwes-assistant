"""
ITF SIWES Approved Institution Adapter
--------------------------------------

Read-only adapter for the official ITF SIWES
"List of Institutions" directory.

The live ITF source is a server-rendered HTML table.

Observed source structure:

    CATEGORY
    S/N | Name | Supervising ITF Area Office
    1   | ...  | ...
    2   | ...  | ...

The adapter converts approved participating-institution rows into DSA's
AcademicDirectorySourceRecord contract.

This adapter does NOT:

- write to the database;
- publish institutions;
- create SourceEvidence rows;
- determine programme-level SIWES configuration.

Those responsibilities belong to later controlled services.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from html import unescape
from pathlib import Path
from html.parser import HTMLParser
from typing import Any, Dict, Iterable, List, Mapping, Optional

import requests

from services.academic_directory_import import (
    AcademicDirectorySourceRecord,
)


ITF_INSTITUTION_DIRECTORY_URL = (
    "https://www.siwes.itf.gov.ng/Identity/LandingPage/Instiland"
)

ITF_SOURCE_NAME = "Industrial Training Fund"
ITF_SOURCE_TYPE = "ITF SIWES Source"

DEFAULT_TIMEOUT_SECONDS = 30


class ITFInstitutionAdapterError(ValueError):
    """Raised when an ITF institution source is invalid."""


@dataclass(frozen=True)
class ITFInstitutionRow:
    """Normalized row from the ITF participating-institution table."""

    serial_number: int
    external_name: str
    supervising_itf_area_office: str
    category: str
    source_url: str = ITF_INSTITUTION_DIRECTORY_URL
    source_metadata: Dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def external_identifier(self) -> str:
        """
        ITF does not expose a stable institution identifier in the observed
        table. Therefore the source serial number is retained as the
        source-row identifier, not treated as a global institutional ID.
        """

        return (
            f"itf:{self.category.lower().replace(' ', '-')}"
            f":{self.serial_number}"
        )

    def to_snapshot(self) -> Dict[str, Any]:
        return {
            "serial_number": self.serial_number,
            "external_name": self.external_name,
            "supervising_itf_area_office": (
                self.supervising_itf_area_office
            ),
            "category": self.category,
            "source_url": self.source_url,
            "source_metadata": dict(self.source_metadata),
        }


class _ITFTableParser(HTMLParser):
    """Extract the actual institution table from the ITF page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)

        self.table_depth = 0
        self.in_table = False
        self.in_row = False
        self.in_cell = False

        self.cell_tag: Optional[str] = None
        self.current_cell: List[str] = []
        self.current_row: List[str] = []

        self.rows: List[List[str]] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()

        if tag == "table":
            self.table_depth += 1

            if self.table_depth == 1:
                self.in_table = True

            return

        if not self.in_table:
            return

        if tag == "tr":
            self.in_row = True
            self.current_row = []
            return

        if self.in_row and tag in ("th", "td"):
            self.in_cell = True
            self.cell_tag = tag
            self.current_cell = []

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            self.current_cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()

        if (
            self.in_cell
            and tag == self.cell_tag
        ):
            value = " ".join(
                unescape(
                    "".join(self.current_cell)
                ).split()
            )

            self.current_row.append(value)

            self.current_cell = []
            self.cell_tag = None
            self.in_cell = False

            return

        if (
            self.in_table
            and self.in_row
            and tag == "tr"
        ):
            if self.current_row:
                self.rows.append(
                    self.current_row
                )

            self.current_row = []
            self.in_row = False

            return

        if tag == "table":
            if self.table_depth > 0:
                self.table_depth -= 1

            if self.table_depth == 0:
                self.in_table = False


class ITFSIWESInstitutionAdapter:
    """Read-only adapter for ITF approved SIWES institutions."""

    source_name = ITF_SOURCE_NAME
    source_type = ITF_SOURCE_TYPE
    directory_url = ITF_INSTITUTION_DIRECTORY_URL

    EXPECTED_HEADER = (
        "s/n",
        "name",
        "supervising itf area office",
    )

    def __init__(
        self,
        *,
        session: Optional[requests.Session] = None,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self.session = (
            session
            or requests.Session()
        )
        self.timeout = timeout

    @staticmethod
    def _clean(value: Any) -> Optional[str]:
        if value is None:
            return None

        value = str(value).strip()

        return value or None

    @classmethod
    def _is_header(
        cls,
        row: List[str],
    ) -> bool:
        if len(row) != 3:
            return False

        normalized = tuple(
            cls._clean(value).lower()
            if cls._clean(value)
            else ""
            for value in row
        )

        return normalized == cls.EXPECTED_HEADER

    @staticmethod
    def _parse_serial(
        value: str,
    ) -> Optional[int]:
        try:
            parsed = int(value)
        except (
            TypeError,
            ValueError,
        ):
            return None

        return (
            parsed
            if parsed > 0
            else None
        )

    @classmethod
    def _is_category_row(
        cls,
        row: List[str],
    ) -> bool:
        """
        ITF category rows contain a single non-empty cell.

        Example:
            ['FEDERAL UNIVERSITIES']
        """

        return (
            len(row) == 1
            and bool(cls._clean(row[0]))
            and not cls._parse_serial(
                cls._clean(row[0])
            )
        )

    @classmethod
    def parse_table_rows(
        cls,
        rows: Iterable[List[str]],
        *,
        reference_url: Optional[str] = None,
    ) -> List[AcademicDirectorySourceRecord]:

        records: List[
            AcademicDirectorySourceRecord
        ] = []

        current_category: Optional[str] = None
        header_seen = False

        for row_number, row in enumerate(
            rows,
            start=1,
        ):

            cleaned = [
                cls._clean(value)
                for value in row
            ]

            cleaned = [
                value
                for value in cleaned
                if value is not None
            ]

            if not cleaned:
                continue

            if cls._is_category_row(
                cleaned
            ):
                current_category = (
                    cleaned[0]
                )
                header_seen = False
                continue

            if cls._is_header(
                cleaned
            ):
                header_seen = True
                continue

            if len(cleaned) != 3:
                raise ITFInstitutionAdapterError(
                    "Unexpected ITF table row "
                    f"at source row {row_number}: "
                    f"{row!r}"
                )

            serial = cls._parse_serial(
                cleaned[0]
            )

            if serial is None:
                raise ITFInstitutionAdapterError(
                    "Expected numeric ITF "
                    f"serial number at source "
                    f"row {row_number}: {row!r}"
                )

            if current_category is None:
                raise ITFInstitutionAdapterError(
                    "Institution row appears "
                    "before an ITF category "
                    f"at source row {row_number}."
                )

            if not header_seen:
                raise ITFInstitutionAdapterError(
                    "Institution row appears "
                    "before the ITF table header "
                    f"at source row {row_number}."
                )

            name = cleaned[1]
            area_office = cleaned[2]

            if not name:
                raise ITFInstitutionAdapterError(
                    "ITF institution name is empty "
                    f"at source row {row_number}."
                )

            if not area_office:
                raise ITFInstitutionAdapterError(
                    "ITF supervising Area Office is "
                    "empty at source row "
                    f"{row_number}."
                )

            row_model = ITFInstitutionRow(
                serial_number=serial,
                external_name=name,
                supervising_itf_area_office=area_office,
                category=current_category,
                source_url=(
                    reference_url
                    or cls.directory_url
                ),
                source_metadata={
                    "source_row_number": row_number,
                },
            )

            records.append(
                cls.to_source_record(
                    row_model
                )
            )

        if not records:
            raise ITFInstitutionAdapterError(
                "No approved ITF institution "
                "records were found."
            )

        return records

    @classmethod
    def parse_directory_html(
        cls,
        html: str,
        *,
        reference_url: Optional[str] = None,
    ) -> List[AcademicDirectorySourceRecord]:

        if not isinstance(html, str):
            raise ITFInstitutionAdapterError(
                "ITF directory HTML must be a string."
            )

        if not html.strip():
            raise ITFInstitutionAdapterError(
                "ITF directory HTML cannot be empty."
            )

        parser = _ITFTableParser()

        try:
            parser.feed(html)
            parser.close()
        except Exception as exc:
            raise ITFInstitutionAdapterError(
                "Unable to parse ITF directory HTML: "
                f"{exc}"
            ) from exc

        if not parser.rows:
            raise ITFInstitutionAdapterError(
                "ITF directory contains no table rows."
            )

        return cls.parse_table_rows(
            parser.rows,
            reference_url=reference_url,
        )

    @classmethod
    def to_source_record(
        cls,
        row: ITFInstitutionRow,
    ) -> AcademicDirectorySourceRecord:

        return AcademicDirectorySourceRecord(
            source_name=cls.source_name,
            source_type=cls.source_type,
            external_identifier=(
                row.external_identifier
            ),
            external_name=row.external_name,
            institution_type=None,
            city=None,
            state=None,
            official_website=None,
            reference_url=row.source_url,
            source_snapshot=row.to_snapshot(),
        )

    def fetch_directory_html(self) -> str:

        response = self.session.get(
            self.directory_url,
            timeout=self.timeout,
            headers={
                "User-Agent": (
                    "DSA Academic Directory "
                    "Research/1.0"
                )
            },
        )

        response.raise_for_status()

        html = response.text

        if not html.strip():
            raise ITFInstitutionAdapterError(
                "ITF directory returned empty HTML."
            )

        return html

    def parse_snapshot(
        self,
        path: str | Path,
    ) -> List[AcademicDirectorySourceRecord]:
        """
        Parse a previously captured ITF institution HTML snapshot.

        This performs no network access and no database writes.
        """

        snapshot_path = Path(path)

        if not snapshot_path.exists():
            raise ITFInstitutionAdapterError(
                f"ITF institution snapshot does not exist: "
                f"{snapshot_path}"
            )

        try:
            html = snapshot_path.read_text(
                encoding="utf-8"
            )
        except OSError as exc:
            raise ITFInstitutionAdapterError(
                f"Unable to read ITF institution snapshot: {exc}"
            ) from exc

        return self.parse_directory_html(
            html,
            reference_url=self.directory_url,
        )

    def fetch_records(
        self,
    ) -> List[AcademicDirectorySourceRecord]:

        html = self.fetch_directory_html()

        return self.parse_directory_html(
            html,
            reference_url=self.directory_url,
        )


