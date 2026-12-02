CREATE SCHEMA IF NOT EXISTS "market";
--> statement-breakpoint
DO $$ BEGIN CREATE TYPE "market"."stored_interval" AS ENUM('1h', '1d'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;--> statement-breakpoint
DO $$ BEGIN CREATE TYPE "market"."model_key" AS ENUM('market_totals', 'market_regime', 'market_breadth', 'power_law', 'dca_valuation'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;--> statement-breakpoint
DO $$ BEGIN CREATE TYPE "market"."option_currency" AS ENUM('BTC', 'ETH'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;--> statement-breakpoint
DO $$ BEGIN CREATE TYPE "market"."option_type" AS ENUM('call', 'put'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;--> statement-breakpoint
DO $$ BEGIN CREATE TYPE "market"."reading_metric" AS ENUM('sentiment', 'btc_volatility_index', 'eth_volatility_index', 'btc_reference_price'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "market"."assets" (
	"symbol" text PRIMARY KEY NOT NULL,
	"name" text NOT NULL,
	"rank" integer NOT NULL,
	"is_active" boolean DEFAULT true NOT NULL,
	"circulating_supply" double precision NOT NULL,
	"price_usd" double precision NOT NULL,
	"change_1h_pct" double precision,
	"change_24h_pct" double precision,
	"change_7d_pct" double precision,
	"volume_24h_usd" double precision NOT NULL,
	"sparkline_7d" double precision[] DEFAULT '{}' NOT NULL,
	"updated_at" timestamp with time zone DEFAULT now() NOT NULL
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "market"."candles" (
	"symbol" text NOT NULL,
	"interval" "market"."stored_interval" NOT NULL,
	"open_time" timestamp with time zone NOT NULL,
	"open" double precision NOT NULL,
	"high" double precision NOT NULL,
	"low" double precision NOT NULL,
	"close" double precision NOT NULL,
	"volume_base" double precision NOT NULL,
	"volume_usd" double precision NOT NULL,
	CONSTRAINT "candles_symbol_interval_open_time_pk" PRIMARY KEY("symbol","interval","open_time")
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "market"."derivative_snapshots" (
	"venue" text NOT NULL,
	"symbol" text NOT NULL,
	"observed_at" timestamp with time zone NOT NULL,
	"open_interest_usd" double precision NOT NULL,
	"funding_rate_8h_pct" double precision,
	CONSTRAINT "derivative_snapshots_symbol_venue_observed_at_pk" PRIMARY KEY("symbol","venue","observed_at")
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "market"."model_snapshots" (
	"model" "market"."model_key" PRIMARY KEY NOT NULL,
	"payload" jsonb NOT NULL,
	"computed_at" timestamp with time zone NOT NULL
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "market"."option_quotes" (
	"instrument" text PRIMARY KEY NOT NULL,
	"currency" "market"."option_currency" NOT NULL,
	"type" "market"."option_type" NOT NULL,
	"strike_usd" double precision NOT NULL,
	"expires_at" timestamp with time zone NOT NULL,
	"mark_iv_pct" double precision NOT NULL,
	"open_interest" double precision NOT NULL,
	"forward_usd" double precision NOT NULL,
	"spot_usd" double precision NOT NULL,
	"observed_at" timestamp with time zone NOT NULL
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "market"."daily_readings" (
	"metric" "market"."reading_metric" NOT NULL,
	"date" date NOT NULL,
	"value" double precision NOT NULL,
	CONSTRAINT "daily_readings_metric_date_pk" PRIMARY KEY("metric","date")
);
--> statement-breakpoint
CREATE TABLE IF NOT EXISTS "market"."sync_state" (
	"job" text PRIMARY KEY NOT NULL,
	"last_success_at" timestamp with time zone,
	"last_failure_at" timestamp with time zone,
	"last_error" text,
	"duration_ms" integer
);
--> statement-breakpoint
CREATE INDEX IF NOT EXISTS "assets_active_rank_idx" ON "market"."assets" USING btree ("is_active","rank");--> statement-breakpoint
CREATE INDEX IF NOT EXISTS "derivative_snapshots_observed_at_idx" ON "market"."derivative_snapshots" USING btree ("observed_at");--> statement-breakpoint
CREATE INDEX IF NOT EXISTS "option_quotes_currency_idx" ON "market"."option_quotes" USING btree ("currency");