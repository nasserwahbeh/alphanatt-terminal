CREATE TABLE IF NOT EXISTS "auth"."completed_imports" (
	"name" text PRIMARY KEY NOT NULL,
	"completed_at" timestamp with time zone DEFAULT now() NOT NULL
);
