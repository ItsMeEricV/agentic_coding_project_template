create table orders (id uuid primary key, status text not null, date_created timestamptz not null default now());
create table invoices (id uuid primary key, order_id uuid not null references orders (id), cents integer not null);
