create table coupons (
  id uuid primary key,
  code text not null,
  percent_off integer not null
);

create table prices (
  sku text primary key,
  cents integer not null
);

create table orders (
  id uuid primary key,
  account_id uuid not null,
  total_cents integer not null,
  date_created timestamptz not null
);
create index orders_account_id on orders (account_id);
