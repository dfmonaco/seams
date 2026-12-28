// Support for the domain, adapter and use case tests: the real Postgres that adapter tests and use case tests run against.
// It is a separate database (<app>_test) in the same Docker Postgres as development,
// migrated by `npm run db:test:prepare`, so tests never touch development data.
import postgres from "postgres";

const DEFAULT_TEST_DATABASE_URL = "postgres://app:app@localhost:5432/app_test";

/**
 * Opens a connection pool to the test database.
 * Used by adapter tests and use case tests; close it with `await testDatabase.end()`.
 *
 * @example
 * const testDatabase = connectTestDatabase();
 * await testDatabase`SELECT 1 AS one`; // → [{ one: 1 }]
 */
export function connectTestDatabase(): postgres.Sql {
  // `??` falls back only when the variable is undefined, so CI can point tests elsewhere.
  return postgres(process.env.TEST_DATABASE_URL ?? DEFAULT_TEST_DATABASE_URL, { max: 5, onnotice: () => {} });
}

/**
 * Empties the given tables before a test, so each test starts from a known state.
 * Truncating (not rolling back a transaction) keeps tests honest for code that opens its
 * own transactions (an upload that also enqueues a job, a worker step).
 * CASCADE also empties tables that reference these ones.
 *
 * @example
 * await truncateTables(testDatabase, ["documents", "jobs"]); // both tables now have 0 rows
 */
export async function truncateTables(
  testDatabase: postgres.Sql,
  tableNames: readonly string[],
): Promise<void> {
  if (tableNames.length === 0) return;
  // sql(identifiers) quotes table names safely; they are never interpolated as raw text.
  await testDatabase`TRUNCATE ${testDatabase(tableNames)} RESTART IDENTITY CASCADE`;
}
