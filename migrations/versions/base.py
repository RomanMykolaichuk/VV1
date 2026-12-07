from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
    CREATE TABLE account(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      login text UNIQUE NOT NULL, secret text NOT NULL, enabled boolean DEFAULT true NOT NULL);
    CREATE TABLE study(id uuid PRIMARY KEY DEFAULT gen_random_uuid(), name text UNIQUE NOT NULL);
    CREATE TABLE membership(person uuid REFERENCES account, study uuid REFERENCES study,
      role text CHECK(role IN ('admin','designer','researcher','teacher','learner','expert','arbiter','auditor')),
      PRIMARY KEY(person,study,role));
    CREATE TABLE audit_event(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      at timestamptz NOT NULL DEFAULT now(), actor text NOT NULL,
      study uuid REFERENCES study, action text NOT NULL);
    """)


def downgrade():
    op.execute("DROP TABLE audit_event,membership,study,account")
