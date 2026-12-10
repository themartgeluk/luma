# Database

LUMA Web ships with a SQLite adapter. Database paths are resolved inside the project directory.

    let database = sqlite("data/app.db")
    let users = database.table("users")
    users.create({name: "TEXT", age: "INTEGER"})
    users.insert({name: "Alex", age: 20})
    let alex = users.find("name", "Alex")
    say users.count()

Supported table helpers are create(columns), insert(values), all(), find(column, value), delete(rowid) and count(). Column/table identifiers are validated; inserted and lookup values are passed as SQLite parameters. For advanced queries, database.execute(sql, params) accepts a SQL statement and a separate parameter list. Do not interpolate untrusted values into SQL strings.

This first adapter is SQLite-only. PostgreSQL adapters and migrations are not included yet. SQLite files should be backed up and kept out of source control when they contain user data.
