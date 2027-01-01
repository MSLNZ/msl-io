"""Classes for reading cells in spreadsheets."""

from __future__ import annotations

import re
import string
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable
    from datetime import date, datetime
    from typing import Any

_cell_regex = re.compile(r"^([A-Z]+)(\d*)$")
_single_cell_regex = re.compile(r"^([A-Z]+)(\d+)$")


class Spreadsheet(ABC):
    """Abstract base class for spreadsheets."""

    def __init__(self, file: str) -> None:
        """Abstract base class for spreadsheets.

        Args:
            file: The location of the spreadsheet on a local hard drive or on a network drive.
        """
        self._file: str = file

    @property
    def file(self) -> str:
        """[str][] &mdash; The location of the spreadsheet on a local hard drive or on a network drive."""
        return self._file

    @abstractmethod
    def read(  # noqa: PLR0913
        self,
        cells: str | None = None,
        sheet: str | None = None,
        *,
        as_datetime: bool = True,
        invalid_date: str | date | datetime | None = None,
        merged: bool = False,
        skip_rows: Iterable[int] | None = None,
    ) -> Any | list[tuple[Any, ...]]:
        """Read values from the spreadsheet.

        !!! warning "You must override this method."

        Args:
            cells: The cell(s) to read. For example, `C9` will return a single value
                and `C9:G20` will return all values in the specified range. If not
                specified then returns all values in the specified `sheet`.
            sheet: The name of the sheet to read the value(s) from. If there is only one
                sheet in the spreadsheet then you do not need to specify the name of the sheet.
            as_datetime: Whether dates should be returned as [datetime][datetime.datetime] or
                [date][datetime.date] objects. If `False`, dates are returned as a string in
                the format of the spreadsheet cell.
            invalid_date: If `None`, an error is raised if a cell contains a value that
                is an invalid date. If not `None`, all cells that contain an invalid date are
                replaced with the specified value.
            merged: Applies to cells that are merged with other cells. The details depend
                on the type of spreadsheet document that is being read. Some documents allow
                the hidden cells that are part of a merger to retain its unmerged value. Other
                documents associate the merged value only with the top-left cell and all
                other cells in the merger are empty.
            skip_rows: Row numbers to skip. The row numbers are as shown when the spreadsheet is
                viewed in the spreadsheet application and are not based on the row number in the
                data that would be returned. For example, if `cells="A3:D10"` and you want to skip
                the data in rows `A5:D5` and `A7:D7` then `skip_rows=[5, 7]` achieves the desired
                result.

        Returns:
            The value(s) of the requested cell(s).
        """

    @abstractmethod
    def sheet_names(self) -> tuple[str, ...]:
        """Get the names of all sheets in the spreadsheet.

        !!! warning "You must override this method."

        Returns:
            The names of all sheets.
        """

    @staticmethod
    def to_letters(index: int) -> str:
        """Convert a column index to column letters.

        Args:
            index: The column index (zero based).

        Returns:
            The corresponding spreadsheet column letter(s).

        **Examples:**
        <!-- invisible-code-block: pycon
        >>> from msl.io.readers.spreadsheet import Spreadsheet
        >>> to_letters = Spreadsheet.to_letters

        -->

        ```pycon
        >>> to_letters(0)
        'A'
        >>> to_letters(1)
        'B'
        >>> to_letters(26)
        'AA'
        >>> to_letters(702)
        'AAA'
        >>> to_letters(494264)
        'ABCDE'

        ```
        """
        letters: list[str] = []
        uppercase = string.ascii_uppercase
        while index >= 0:
            div, mod = divmod(index, 26)
            letters.append(uppercase[mod])
            index = div - 1
        return "".join(letters[::-1])

    @staticmethod
    def to_indices(cell: str) -> tuple[int | None, int]:
        """Convert a string representation of a cell to row and column indices.

        Args:
            cell: The cell. Can be letters only (a column) or letters and a number
                (a column and a row).

        Returns:
            The *(row_index, column_index)*. If `cell` does not contain a row number
                then the row index is `None`. The row and column index are zero based.

        **Examples:**
        <!-- invisible-code-block: pycon
        >>> from msl.io.readers.spreadsheet import Spreadsheet
        >>> to_indices = Spreadsheet.to_indices

        -->

        ```pycon
        >>> to_indices("A")
        (None, 0)
        >>> to_indices("A1")
        (0, 0)
        >>> to_indices("AA10")
        (9, 26)
        >>> to_indices("AAA111")
        (110, 702)
        >>> to_indices("MSL123456")
        (123455, 9293)
        >>> to_indices("BIPM")
        (None, 41664)

        ```
        """
        match = _cell_regex.match(cell)
        if not match:
            msg = f"Invalid cell {cell!r}"
            raise ValueError(msg)

        letters, numbers = match.groups()
        row = max(0, int(numbers) - 1) if numbers else None
        uppercase = string.ascii_uppercase
        col: int = sum((26**i) * (1 + uppercase.index(c)) for i, c in enumerate(letters[::-1]))
        return row, col - 1


def to_ranges(cells: str) -> tuple[bool, int, int | None, list[int]]:
    """Convert `cells` to `(is-range, r1, r2, columns)`."""
    if _single_cell_regex.match(cells):  # special case
        r1, c1 = Spreadsheet.to_indices(cells)
        if r1 is None:
            r1 = 0
        return False, r1, r1 + 1, [c1]

    r1, r2 = None, None
    cols: list[int] = []
    for c in cells.split(","):
        first, *second = c.split(":")
        ra, c1 = Spreadsheet.to_indices(first)
        if ra is not None:
            r1 = ra if r1 is None else min(r1, ra)
        rb, c2 = Spreadsheet.to_indices(second[0]) if second else (None, c1)
        if rb is not None:
            rb += 1
            r2 = rb if r2 is None else max(r2, rb)
        cols.extend(range(c1, c2 + 1))

    if r1 is None:
        r1 = 0

    return True, r1, r2, cols
