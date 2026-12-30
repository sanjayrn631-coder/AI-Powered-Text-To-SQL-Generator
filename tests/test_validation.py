import pytest

from text_to_sql.preprocessing import parse_schema
from text_to_sql.validator import validate_sql


@pytest.mark.parametrize("sql", [
    "SELECT * FROM users",
    "SELECT COUNT(*) FROM users",
    "SELECT NAME FROM Users WHERE City = 'Bengaluru';",
    "SELECT * FROM users WHERE age BETWEEN 20 AND 30 ORDER BY age DESC LIMIT 5",
    "SELECT city, AVG(age) AS a FROM users GROUP BY city HAVING COUNT(*) > 1 ORDER BY a",
    "WITH adults AS (SELECT name FROM users WHERE age > 18) SELECT name FROM adults",
    "SELECT name FROM users WHERE age > (SELECT AVG(age) FROM users)",
    "SELECT strftime('%Y', 'now'), date('now'), IFNULL(city, '-') FROM users",
])
def test_valid_sql(schema, sql):
    result = validate_sql(sql, schema)
    assert result.valid, result.reason


@pytest.mark.parametrize("sql", [
    "", "SELEC name FROM users",
    "SELECT salary FROM users",
    "SELECT name FROM employees",
    "SELECT u.salary FROM users u",
    'SELECT "salary" FROM users',
    "SELECT name FROM main.users",
    "SELECT * FROM sqlite_master",
    "DELETE FROM users",
    "UPDATE users SET age = 1",
    "DROP TABLE users",
    "CREATE TABLE x (id INT)",
    "PRAGMA table_info(users)",
    "ATTACH DATABASE 'x' AS y",
    "SELECT name FROM users; DROP TABLE users",
    "SELECT * INTO copy FROM users",
    "WITH d AS (DELETE FROM users RETURNING *) SELECT * FROM d",
    "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT n FROM r",
    "SELECT load_extension('x')",
    "WITH users AS (SELECT 1 AS id UNION ALL SELECT id+1 FROM users) SELECT id FROM users",
    "WITH r AS (SELECT 1 AS n UNION ALL SELECT n+1 FROM r) SELECT n FROM r",
    "SELECT * FROM pragma_table_info('users')",
    "SELECT * FROM users WHERE name IN sqlite_master",
    "SELECT randomblob(1000000000) FROM users",
    "SELECT printf('%s', name) FROM users",
    "SELECT (WITH t AS (SELECT 1) SELECT * FROM t) FROM t",
    "SELECT name FROM users UNION SELECT city FROM users",
])
def test_rejected_sql(schema, sql):
    result = validate_sql(sql, schema)
    assert not result.valid and result.reason


def test_join_uses_supplied_schema():
    schema = parse_schema("p(id INT, title TEXT)\ns(id INT, p_id INT)")
    result = validate_sql("SELECT p.title FROM p JOIN s ON s.p_id = p.id", schema)
    assert result.valid, result.reason
    assert result.tables_used == ["p", "s"]
    assert not validate_sql("SELECT id FROM p JOIN s ON s.p_id = p.id", schema).valid
