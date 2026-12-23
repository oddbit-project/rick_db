import json
import re


class SqlError(Exception):
    pass


class Literal:
    """
    Representation class for literal expressions

    """

    def __init__(self, literal):
        self._literal = literal

    def __str__(self):
        return self._literal


# because Literal is also a typing keyword
class L(Literal):
    pass


def key_to_path(key):
    """
    Convert an object key or array index to a JSON path. Keys that are not plain
    identifiers are quoted, unless they contain path syntax.

    :param key: object key, array index, or JSON path
    :return: JSON path, e.g. $.name, $."first-name" or $[0]
    """
    if isinstance(key, int):
        return f"$[{key}]"
    key = str(key)
    if key == "$" or key.startswith(("$.", "$[", "$*")):
        return key
    if not re.search(r'[.\[*"]', key) and not re.fullmatch(r"[A-Za-z_]\w*", key, re.A):
        key = json.dumps(key, ensure_ascii=False)
    return f"$.{key}"


class JsonField:
    """
    Specialized class for working with JSON/JSONB fields.

    This class provides a convenient way to work with JSON fields in SQL
    queries, supporting operations like extracting values and checking
    for the existence of paths.
    """

    # SQL expression of a nested field; None for a plain column
    _nested = None

    def __init__(self, field_name, dialect=None):
        """
        Initialize a JsonField

        :param field_name: The name of the JSON field
        :param dialect: Optional SQL dialect to use for JSON operations
        """
        self.field_name = field_name
        self.dialect = dialect

    @property
    def _source(self):
        """
        Field that operations apply to: the column name, or a Literal if nested
        """
        return self.field_name if self._nested is None else self._nested

    @property
    def _search_source(self):
        """
        Field that contains() and has_path() apply to
        """
        return self._source

    def _extract_nested(self, key):
        """
        Expression for a key that keeps the JSON type, as json_extract() may
        return text, which can't be accessed any further

        :param key: key or path
        :return: SQL expression string
        """
        extract = getattr(
            self.dialect, "json_extract_object", self.dialect.json_extract
        )
        return extract(self._source, key)

    def _escape_path(self, path):
        """
        Escape a path for the generic (no JSON-capable dialect) expressions

        :param path: JSON path
        :return: escaped string, without enclosing quotes
        """
        escaped = str(path).replace("'", "''")
        if not getattr(self.dialect, "literal_backslash", False):
            # possibly MySQL, which treats backslash as an escape character
            escaped = escaped.replace("\\", "\\\\")
        return escaped

    def extract(self, path, alias=None):
        """
        Extract a value from the JSON field

        :param path: JSON path to extract
        :param alias: Optional alias for the result
        :return: Literal SQL expression
        """
        if self.dialect and self.dialect.json_support:
            expr = self.dialect.json_extract(self._source, path, alias)
            return Literal(expr)
        escaped = self._escape_path(path)
        return Literal(f"JSON_EXTRACT({self.field_name}, '{escaped}')")

    def extract_text(self, path, alias=None):
        """
        Extract a value as text from the JSON field

        :param path: JSON path to extract
        :param alias: Optional alias for the result
        :return: Literal SQL expression
        """
        if self.dialect and self.dialect.json_support:
            expr = self.dialect.json_extract_text(self._source, path, alias)
            return Literal(expr)
        escaped = self._escape_path(path)
        return Literal(f"JSON_EXTRACT({self.field_name}, '{escaped}')")

    def contains(self, value):
        """
        Check if the JSON field contains a value.

        The generated SQL uses a parameter placeholder for the value.
        The value argument is not interpolated into the SQL string;
        it should be passed separately to the query executor for parameter binding.

        :param value: Value to check for (used for parameter binding, not interpolated into SQL)
        :return: Literal SQL expression
        """
        if self.dialect and self.dialect.json_support:
            expr = self.dialect.json_contains(self._search_source, value)
            return Literal(expr)
        return Literal(f"JSON_CONTAINS({self.field_name}, ?)")

    def has_path(self, path):
        """
        Check if a path exists in the JSON field

        :param path: Path to check
        :return: Literal SQL expression
        """
        if self.dialect and self.dialect.json_support:
            expr = self.dialect.json_contains_path(self._search_source, path)
            return Literal(expr)
        escaped = self._escape_path(path)
        return Literal(f"JSON_CONTAINS_PATH({self.field_name}, 'one', '{escaped}')")

    def __str__(self):
        return self.field_name

    # Support for -> operator overloading for easier path access
    def __getitem__(self, key):
        """
        Allow dictionary-style access to JSON fields using square brackets.

        Example:
            json_field = JsonField('data')
            json_field['name']  # Returns the expression to extract the 'name' field
        """
        if self.dialect and self.dialect.json_support:
            key = self.dialect._json_key(key)
            result = JsonField(
                self.dialect.json_extract(self._source, key), self.dialect
            )
            result._nested = Literal(self._extract_nested(key))
            return result
        escaped = self._escape_path(key_to_path(key))
        field_path = f"JSON_EXTRACT({self.field_name}, '{escaped}')"
        return JsonField(field_path, self.dialect)


class PgJsonField(JsonField):
    """
    PostgreSQL-specific JSON field implementation with extended functionality.
    """

    def __init__(self, field_name, dialect=None, is_jsonb=True):
        """
        Initialize a PostgreSQL JsonField

        :param field_name: The name of the JSON field
        :param dialect: Optional SQL dialect to use
        :param is_jsonb: Whether the field is JSONB (True) or JSON (False)
        """
        super().__init__(field_name, dialect)
        self.is_jsonb = is_jsonb

    @property
    def _search_source(self):
        """
        Field that contains() and has_path() apply to; PostgreSQL only has these
        operators for jsonb
        """
        if self.is_jsonb or not hasattr(self.dialect, "json_path_query"):
            return self._source
        return Literal(f"{self.dialect._json_field_expr(self._source)}::jsonb")

    def extract_object(self, path, alias=None):
        """
        Extract a JSON object using the -> operator

        :param path: JSON path to extract
        :param alias: Optional alias for the result
        :return: Literal SQL expression
        """
        if self.dialect and hasattr(self.dialect, "json_extract_object"):
            expr = self.dialect.json_extract_object(self._source, path, alias)
            return Literal(expr)
        return self.extract(path, alias)

    def path_query(self, path, alias=None):
        """
        PostgreSQL specific jsonpath query (for PostgreSQL 12+)

        :param path: jsonpath expression
        :param alias: Optional alias for the result
        :return: Literal SQL expression
        """
        if self.dialect and hasattr(self.dialect, "json_path_query"):
            expr = self.dialect.json_path_query(self._source, path, alias)
            return Literal(expr)
        return self.has_path(path)

    def as_jsonb(self):
        """
        Cast field to JSONB type

        :return: This instance with JSONB type set to True
        """
        self.is_jsonb = True
        return self

    def as_json(self):
        """
        Cast field to JSON type

        :return: This instance with JSONB type set to False
        """
        self.is_jsonb = False
        return self

    def __getitem__(self, key):
        """
        Allow dictionary-style access to JSON fields using PostgreSQL arrow operators.

        Example:
            json_field = PgJsonField('data')
            json_field['name']  # Returns an object representing data->'name'
        """
        # For PostgreSQL we use -> which preserves the JSON type. The key is a
        # string literal (single-quoted), with embedded quotes escaped; double
        # quotes would be parsed as an identifier reference, not a JSON key.
        if self.dialect and self.dialect.json_support:
            field_path = f"{self.field_name}->{self.dialect._quote_str(key)}"
            nested = self._extract_nested(self.dialect._json_key(key))
        else:
            field_path = f"{self.field_name}->'{self._escape_path(key)}'"
            nested = field_path
        result = PgJsonField(field_path, self.dialect, self.is_jsonb)
        # parenthesised, as a cast would otherwise apply to the key only
        result._nested = Literal(f"({nested})")
        return result

    def __str__(self):
        """
        String representation of the field with appropriate type cast
        """
        if self.is_jsonb:
            return f"{self._source}::jsonb"
        return f"{self._source}::json"


class Fn:
    """
    SQL function helpers that return Literal instances.

    Use with dict-style column definitions for aliasing:
        Select(dialect).from_(User, {Fn.count("*"): "total"})
        Select(dialect).from_(User, {User.name: None, Fn.sum("amount"): "total_amount"})
    """

    _COUNT_STAR = Literal("COUNT(*)")

    # Aggregate functions
    @staticmethod
    def count(field="*"):
        if field == "*":
            return Fn._COUNT_STAR
        return Literal(f"COUNT({field})")

    @staticmethod
    def sum(field):
        return Literal(f"SUM({field})")

    @staticmethod
    def avg(field):
        return Literal(f"AVG({field})")

    @staticmethod
    def min(field):
        return Literal(f"MIN({field})")

    @staticmethod
    def max(field):
        return Literal(f"MAX({field})")

    # Math functions
    @staticmethod
    def abs(field):
        return Literal(f"ABS({field})")

    @staticmethod
    def ceil(field):
        return Literal(f"CEIL({field})")

    @staticmethod
    def floor(field):
        return Literal(f"FLOOR({field})")

    @staticmethod
    def round(field, decimals=None):
        if decimals is not None:
            return Literal(f"ROUND({field}, {int(decimals)})")
        return Literal(f"ROUND({field})")

    @staticmethod
    def power(field, exponent):
        return Literal(f"POWER({field}, {exponent})")

    @staticmethod
    def sqrt(field):
        return Literal(f"SQRT({field})")

    @staticmethod
    def mod(field, divisor):
        return Literal(f"MOD({field}, {divisor})")

    @staticmethod
    def sign(field):
        return Literal(f"SIGN({field})")

    @staticmethod
    def trunc(field, decimals=None):
        if decimals is not None:
            return Literal(f"TRUNC({field}, {int(decimals)})")
        return Literal(f"TRUNC({field})")

    # General functions
    @staticmethod
    def coalesce(*fields):
        return Literal(f"COALESCE({', '.join(str(f) for f in fields)})")

    @staticmethod
    def cast(field, type_name):
        return Literal(f"CAST({field} AS {type_name})")


class Sql:
    DISTINCT = "distinct"
    COLUMNS = "columns"
    FROM = "from"
    LATERAL = "lateral"
    UNION = "union"
    WHERE = "where"
    GROUP = "group"
    HAVING = "having"
    ORDER = "order"
    LIMIT_OFFSET = "limitoffset"
    FOR_UPDATE = "forupdate"
    ANONYMOUS = "_"

    JOIN = "JOIN"
    INNER_JOIN = "INNER JOIN"
    LEFT_JOIN = "LEFT JOIN"
    RIGHT_JOIN = "RIGHT JOIN"
    FULL_JOIN = "FULL JOIN"
    CROSS_JOIN = "CROSS JOIN"
    NATURAL_JOIN = "NATURAL JOIN"
    INNER_JOIN_LATERAL = "INNER JOIN LATERAL"
    LEFT_JOIN_LATERAL = "LEFT JOIN LATERAL"
    SQL_LATERAL = "LATERAL"

    SQL_WILDCARD = "*"
    SQL_SELECT = "SELECT"
    SQL_UNION = "UNION"
    SQL_UNION_ALL = "UNION ALL"
    SQL_FROM = "FROM"
    SQL_WHERE = "WHERE"
    SQL_DISTINCT = "DISTINCT"
    SQL_GROUP_BY = "GROUP BY"
    SQL_ORDER_BY = "ORDER BY"
    SQL_HAVING = "HAVING"
    SQL_FOR_UPDATE = "FOR UPDATE"
    SQL_AND = "AND"
    SQL_AS = "AS"
    SQL_OR = "OR"
    SQL_ON = "ON"
    SQL_ASC = "ASC"
    SQL_DESC = "DESC"
    SQL_OFFSET = "OFFSET"
    SQL_LIMIT = "LIMIT"
    SQL_INSERT = "INSERT INTO"
    SQL_VALUES = "VALUES"
    SQL_RETURNING = "RETURNING"
    SQL_LIST_DELIMITER_LEFT = "("
    SQL_LIST_DELIMITER_RIGHT = ")"
    SQL_ALL = "ALL"
    SQL_DELETE = "DELETE FROM"
    SQL_CASCADE = "CASCADE"
    SQL_UPDATE = "UPDATE"
    SQL_SET = "SET"
    SQL_WITH = "WITH"
    SQL_NOT_MATERIALIZED = "NOT MATERIALIZED"
    SQL_RECURSIVE = "RECURSIVE"


class SqlStatement:
    def assemble(self) -> tuple:
        pass
