const { Connection, Request } = require("tedious");

const { TOKEN, SERVER, DATABASE, QUERY } = process.env;
const conn = new Connection({
  server: SERVER,
  authentication: { type: "azure-active-directory-access-token", options: { token: TOKEN } },
  options: { database: DATABASE, encrypt: true, port: 1433, rowCollectionOnRequestCompletion: true },
});

conn.on("connect", (err) => {
  if (err) {
    console.error(err.message);
    process.exit(1);
  }
  conn.execSql(new Request(QUERY, (e, _n, rows) => {
    if (e) {
      console.error(e.message);
      process.exit(1);
    }
    console.log(JSON.stringify(rows.map((r) => r.map((c) => String(c.value)))));
    conn.close();
  }));
});
conn.connect();
