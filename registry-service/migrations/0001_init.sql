CREATE TABLE IF NOT EXISTS publishers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT NOT NULL UNIQUE,
  token_hash TEXT NOT NULL UNIQUE,
  created_at TEXT NOT NULL,
  revoked_at TEXT
);
CREATE TABLE IF NOT EXISTS packages (
  name TEXT PRIMARY KEY,
  description TEXT NOT NULL,
  category TEXT NOT NULL,
  keywords TEXT NOT NULL DEFAULT '[]',
  repository TEXT,
  documentation TEXT,
  downloads INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS package_owners (
  package_name TEXT NOT NULL REFERENCES packages(name) ON DELETE CASCADE,
  publisher TEXT NOT NULL REFERENCES publishers(username) ON DELETE CASCADE,
  added_at TEXT NOT NULL,
  PRIMARY KEY (package_name, publisher)
);
CREATE TABLE IF NOT EXISTS versions (
  package_name TEXT NOT NULL REFERENCES packages(name) ON DELETE CASCADE,
  version TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  dependencies TEXT NOT NULL DEFAULT '{}',
  release_notes TEXT NOT NULL DEFAULT '',
  publisher TEXT NOT NULL,
  published_at TEXT NOT NULL,
  PRIMARY KEY (package_name, version)
);
CREATE INDEX IF NOT EXISTS idx_packages_updated ON packages(updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_packages_downloads ON packages(downloads DESC);
CREATE INDEX IF NOT EXISTS idx_packages_category ON packages(category);
CREATE INDEX IF NOT EXISTS idx_versions_published ON versions(package_name, published_at DESC);
