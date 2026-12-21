-- SQL dump generated using DBML (dbml.dbdiagram.io)
-- Database: PostgreSQL
-- Generated at: 2026-12-21T05:17:34.913Z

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
