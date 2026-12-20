# ER and data model

Identify the authoritative schema source: migrations, explicit SQL DDL, then ORM mapping or supplied database introspection. Do not connect to a production database or run migrations. Review CREATE TABLE, ALTER TABLE, constraints, unique indexes and subsequent drops/renames in migration order. Do not treat obsolete tables from old migrations as current.

List tables, primary keys, foreign keys, unique/nullability rules and column types as supported. Infer maximum multiplicity from foreign key uniqueness, and minimum from nullability where valid; leave unknown when constraints do not establish it. A many-to-many bridge requires actual foreign keys; distinguish join entities with attributes. Do not conflate object properties with database columns. Annotate differences between physical schema and ORM mapping.

Use Mermaid erDiagram or PlantUML entity syntax; show concise overview and, for complete detail, split by module. Keep evidence.md with migration identifiers and lines for current table/constraint definitions. Mark dynamic SQL, nonrelational stores and unparsed migrations as coverage gaps.
