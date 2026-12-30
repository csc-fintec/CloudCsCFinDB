-- SQL dump generated using DBML (dbml.dbdiagram.io)
-- Database: PostgreSQL
-- Generated at: 2026-12-24T19:08:31.051Z

---DROP DATABASE googled_info;
--CREATE DATABASE googled_info;

CREATE TYPE "FinancialTypes" AS ENUM (
  'BANK',
  'CCARD',
  'BROKER',
  'DIGITAL',
  'UNKNOWN'
);

CREATE TYPE "VendorTypes" AS ENUM (
  'GENERAL',
  'MERCHANT',
  'INSURANCE',
  'GOVERNMENT'
);

CREATE TABLE "Financial_addresses" (
  "id" bigint UNIQUE PRIMARY KEY NOT NULL,
  "location_name" varchar(100),
  "address" varchar(255),
  "city" varchar(255),
  "state" varchar(2),
  "zipcode" varchar(5),
  "country" varchar(20),
  "phoneno" varchar(20)
);

CREATE TABLE "Vendor_addresses" (
  "id" bigint UNIQUE PRIMARY KEY NOT NULL,
  "business_name" varchar(100),
  "address" varchar(255),
  "city" varchar(255),
  "state" varchar(2),
  "zipcode" varchar(5),
  "country" varchar(20),
  "phoneno" varchar(20)
);

CREATE TABLE "Financials" (
  "id" bigint UNIQUE PRIMARY KEY NOT NULL,
  "type" "FinancialTypes",
  "institution" varchar(100),
  "accnumb_abrv" varchar(20),
  "account_desc" varchar(100),
  "routing_numb" varchar(20),
  "account_numb" varchar(20),
  "balance" numeric(5,4),
  "interest_rate" numeric(5,4),
  "expiration_date" date,
  "addr_id" bigint NOT NULL
);

CREATE TABLE "Vendors" (
  "id" bigint UNIQUE PRIMARY KEY NOT NULL,
  "type" "VendorTypes",
  "business_name" varchar(100),
  "shrt_desc" varchar(255),
  "full_desc" varchar(512),
  "website" varchar(255),
  "addr_id" bigint NOT NULL
);

ALTER TABLE "Financials" ADD FOREIGN KEY ("addr_id") REFERENCES "Financial_addresses" ("id") DEFERRABLE INITIALLY IMMEDIATE;

ALTER TABLE "Vendors" ADD FOREIGN KEY ("addr_id") REFERENCES "Vendor_addresses" ("id") DEFERRABLE INITIALLY IMMEDIATE;
