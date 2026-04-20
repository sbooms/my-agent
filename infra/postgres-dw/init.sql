-- AINa DW: Financial sample data
-- Schema creation

CREATE TABLE delinquency_rates (
    id SERIAL PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    product_type VARCHAR(50) NOT NULL,
    delinquency_rate DECIMAL(5,2) NOT NULL,
    total_amount BIGINT NOT NULL,
    delinquent_amount BIGINT NOT NULL
);

CREATE TABLE loans (
    id SERIAL PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL,
    customer_name VARCHAR(100) NOT NULL,
    product_type VARCHAR(50) NOT NULL,
    loan_amount BIGINT NOT NULL,
    interest_rate DECIMAL(4,2) NOT NULL,
    loan_date DATE NOT NULL,
    maturity_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL
);

CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    account_number VARCHAR(20) NOT NULL,
    customer_id VARCHAR(20) NOT NULL,
    transaction_type VARCHAR(10) NOT NULL,
    amount BIGINT NOT NULL,
    balance_after BIGINT NOT NULL,
    counterpart VARCHAR(100),
    description VARCHAR(200),
    transaction_date TIMESTAMP NOT NULL
);

-- Seed data: delinquency_rates (200 rows: 2020-2024, 12 months, 4 product types)
INSERT INTO delinquency_rates (year, month, product_type, delinquency_rate, total_amount, delinquent_amount)
SELECT
    y, m, pt,
    ROUND((RANDOM() * 4 + 0.5 +
        CASE pt
            WHEN '주택담보대출' THEN -0.3
            WHEN '신용대출' THEN 1.5
            WHEN '자동차대출' THEN 0.3
            WHEN '카드론' THEN 2.0
        END +
        CASE WHEN y >= 2022 AND m >= 6 THEN 0.8 ELSE 0 END
    )::numeric, 2) as delinquency_rate,
    (RANDOM() * 900000000000 + 100000000000)::bigint as total_amount,
    (RANDOM() * 50000000000 + 1000000000)::bigint as delinquent_amount
FROM
    generate_series(2020, 2024) as y,
    generate_series(1, 12) as m,
    unnest(ARRAY['주택담보대출', '신용대출', '자동차대출', '카드론']) as pt;

-- Seed data: loans (150 rows)
INSERT INTO loans (customer_id, customer_name, product_type, loan_amount, interest_rate, loan_date, maturity_date, status)
SELECT
    'CUST-' || LPAD(i::text, 3, '0'),
    '고객' || i,
    (ARRAY['주택담보대출', '신용대출', '자동차대출', '카드론'])[1 + (i % 4)],
    (RANDOM() * 490000000 + 10000000)::bigint,
    ROUND((RANDOM() * 8 + 2)::numeric, 2),
    CURRENT_DATE - (RANDOM() * 1000)::int,
    CURRENT_DATE + (RANDOM() * 1000)::int,
    (ARRAY['정상', '정상', '정상', '연체', '완제', '부실'])[1 + (i % 6)]
FROM generate_series(1, 150) as i;

-- Seed data: transactions (200 rows)
INSERT INTO transactions (account_number, customer_id, transaction_type, amount, balance_after, counterpart, description, transaction_date)
SELECT
    '110-' || LPAD((100 + (i % 50))::text, 3, '0') || '-' || LPAD((1000 + i)::text, 6, '0'),
    'CUST-' || LPAD(((i % 50) + 1)::text, 3, '0'),
    (ARRAY['입금', '출금', '이체'])[1 + (i % 3)],
    (RANDOM() * 49990000 + 10000)::bigint,
    (RANDOM() * 50000000)::bigint,
    CASE (i % 3) WHEN 0 THEN '(주)급여이체' WHEN 1 THEN '카드결제' ELSE '홍길동' END,
    CASE (i % 3) WHEN 0 THEN '급여' WHEN 1 THEN '생활비' ELSE '개인이체' END,
    CURRENT_TIMESTAMP - (RANDOM() * 365)::int * INTERVAL '1 day' - (RANDOM() * 86400)::int * INTERVAL '1 second'
FROM generate_series(1, 200) as i;

-- Read-only: revoke write on public schema for dw_user
-- (Applied at container level - dw_user only has SELECT)
