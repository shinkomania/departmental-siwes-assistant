from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
import re
from typing import Dict, List, Optional
from urllib.request import Request, urlopen


ITF_SIWES_COURSE_DIRECTORY_URL = (
    "https://www.siwes.itf.gov.ng/Identity/LandingPage/courseland"
)

ITF_SIWES_COURSE_SOURCE_NAME = "Industrial Training Fund (ITF)"
ITF_SIWES_COURSE_SOURCE_TYPE = "ITF_SIWES_COURSE_DIRECTORY"


class ITFSIWESCourseAdapterError(ValueError):
    """Raised when the ITF SIWES course source is invalid."""


@dataclass(frozen=True)
class ITFSIWESCourseRecord:
    regulator: str
    discipline: str
    course_name: str
    external_identifier: str
    source_name: str = ITF_SIWES_COURSE_SOURCE_NAME
    source_type: str = ITF_SIWES_COURSE_SOURCE_TYPE
    reference_url: str = ITF_SIWES_COURSE_DIRECTORY_URL
    metadata: Dict[str, object] = field(default_factory=dict)


class _ITFCourseTableParser(HTMLParser):
    """Parse the single ITF course table without external dependencies."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self._table_depth = 0
        self._in_target_table = False
        self._in_row = False
        self._in_cell = False
        self._cell_tag = None
        self._cell_parts = []
        self._current_row = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()

        if tag == "table":
            self._table_depth += 1
            if self._table_depth == 1:
                self._in_target_table = True
            return

        if not self._in_target_table:
            return

        if tag == "tr":
            self._in_row = True
            self._current_row = []
            return

        if self._in_row and tag in ("td", "th"):
            self._in_cell = True
            self._cell_tag = tag
            self._cell_parts = []

    def handle_data(self, data):
        if self._in_cell:
            self._cell_parts.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()

        if self._in_cell and tag == self._cell_tag:
            value = " ".join("".join(self._cell_parts).split())
            self._current_row.append(value)
            self._cell_parts = []
            self._cell_tag = None
            self._in_cell = False
            return

        if self._in_target_table and self._in_row and tag == "tr":
            if self._current_row:
                self.rows.append(self._current_row)

            self._current_row = []
            self._in_row = False
            return

        if tag == "table":
            self._table_depth -= 1

            if self._table_depth == 0:
                self._in_target_table = False


class ITFSIWESCourseAdapter:
    """
    Adapter for ITF's published SIWES disciplines/courses catalogue.

    The source groups approved SIWES courses beneath regulatory sections
    representing NUC, NBTE and NCCE. The adapter preserves that regulatory
    context instead of merging similarly named courses across regulators.
    """

    REGULATORS = {
        "NUC": "NATIONAL UNIVERSITY COMMISSION",
        "NBTE": "NATIONAL BOARD FOR TECHNICAL EDUCATION",
        "NCCE": "NATIONAL COMMISSION FOR COLLEGES OF EDUCATION",
    }

    SECTION_PATTERN = re.compile(
        r"^\d+\.\s+LIST OF DISCIPLINES/COURSES APPROVED BY\s+(.+)$",
        re.IGNORECASE,
    )

    DISCIPLINE_PATTERN = re.compile(
        r"^\d+\s+(.+)$"
    )

    HEADER_VALUES = {
        ("S/N", "Course Name"),
        ("S/N", "Course name"),
    }

    def __init__(
        self,
        *,
        session=None,
        timeout: int = 30,
        reference_url: str = ITF_SIWES_COURSE_DIRECTORY_URL,
    ):
        self.session = session
        self.timeout = timeout
        self.reference_url = reference_url

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join((value or "").split()).strip()

    @classmethod
    def _regulator_from_heading(cls, heading: str) -> Optional[str]:
        normalized = cls._normalize(heading).upper()

        for regulator, expected_name in cls.REGULATORS.items():
            if expected_name in normalized:
                return regulator

        return None

    @classmethod
    def _stable_identifier(
        cls,
        regulator: str,
        discipline: str,
        course_name: str,
    ) -> str:
        parts = (
            regulator,
            cls._normalize(discipline),
            cls._normalize(course_name),
        )

        normalized = "|".join(
            part.upper()
            for part in parts
        )

        return re.sub(r"[^A-Z0-9]+", "-", normalized).strip("-")

    @classmethod
    def parse_html(cls, html: str) -> List[ITFSIWESCourseRecord]:
        if not isinstance(html, str) or not html.strip():
            raise ITFSIWESCourseAdapterError(
                "ITF SIWES course source is empty."
            )

        parser = _ITFCourseTableParser()
        parser.feed(html)
        parser.close()

        if not parser.rows:
            raise ITFSIWESCourseAdapterError(
                "ITF SIWES course source contains no table rows."
            )

        records = []
        regulator = None
        discipline = None

        for row in parser.rows:
            values = [
                cls._normalize(value)
                for value in row
                if cls._normalize(value)
            ]

            if not values:
                continue

            if len(values) == 1:
                value = values[0]

                source_match = cls.SECTION_PATTERN.match(value)

                if source_match:
                    regulator = cls._regulator_from_heading(
                        source_match.group(1)
                    )
                    discipline = None
                    continue

                discipline_match = cls.DISCIPLINE_PATTERN.match(value)

                if (
                    regulator
                    and discipline_match
                    and not value.upper().startswith("S/N")
                ):
                    candidate = cls._normalize(
                        discipline_match.group(1)
                    )

                    if candidate:
                        discipline = candidate

                continue

            if len(values) != 2:
                continue

            pair = tuple(values)

            if pair in cls.HEADER_VALUES:
                continue

            serial, course_name = values

            if not regulator or not discipline:
                raise ITFSIWESCourseAdapterError(
                    "ITF course row appeared before a valid "
                    "regulator and discipline heading."
                )

            if not serial.isdigit():
                raise ITFSIWESCourseAdapterError(
                    f"Invalid ITF course serial number: {serial!r}"
                )

            if not course_name:
                raise ITFSIWESCourseAdapterError(
                    "ITF course row contains an empty course name."
                )

            records.append(
                ITFSIWESCourseRecord(
                    regulator=regulator,
                    discipline=discipline,
                    course_name=course_name,
                    external_identifier=cls._stable_identifier(
                        regulator,
                        discipline,
                        course_name,
                    ),
                    reference_url=ITF_SIWES_COURSE_DIRECTORY_URL,
                    metadata={
                        "itf_serial_number": int(serial),
                        "regulator": regulator,
                        "discipline": discipline,
                    },
                )
            )

        if not records:
            raise ITFSIWESCourseAdapterError(
                "ITF SIWES course source produced no course records."
            )

        return records

    def fetch_course_html(self) -> str:
        if self.session is not None:
            response = self.session.get(
                self.reference_url,
                timeout=self.timeout,
            )

            status_code = getattr(response, "status_code", 200)

            if status_code != 200:
                raise ITFSIWESCourseAdapterError(
                    f"ITF course source returned HTTP {status_code}."
                )

            return response.text

        request = Request(
            self.reference_url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 "
                    "Chrome/153 Safari/537.36"
                )
            },
        )

        try:
            with urlopen(request, timeout=self.timeout) as response:
                status_code = getattr(response, "status", 200)

                if status_code != 200:
                    raise ITFSIWESCourseAdapterError(
                        f"ITF course source returned HTTP {status_code}."
                    )

                return response.read().decode("utf-8", errors="replace")

        except ITFSIWESCourseAdapterError:
            raise
        except Exception as exc:
            raise ITFSIWESCourseAdapterError(
                f"Unable to fetch ITF course source: {exc}"
            ) from exc

    def fetch_records(self) -> List[ITFSIWESCourseRecord]:
        return self.parse_html(self.fetch_course_html())

    def parse_snapshot(
        self,
        path: str | Path,
    ) -> List[ITFSIWESCourseRecord]:
        snapshot = Path(path).read_text(
            encoding="utf-8"
        )

        return self.parse_html(snapshot)
