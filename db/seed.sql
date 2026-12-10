INSERT INTO customers (id, full_name, email) VALUES
 (1, 'Tendai Moyo',   'tendai@example.com'),
 (2, 'Rudo Chikafu',  'rudo@example.com'),
 (3, 'Farai Ncube',   'farai@example.com'),
 (4, 'Nyasha Dube',   'nyasha@example.com');   -- never sends a transfer

INSERT INTO recipients (id, customer_id, full_name, phone) VALUES
 (1, 1, 'Grace Moyo',       '+263770000001'),
 (2, 1, 'Tafadzwa Moyo',    '+263770000002'),
 (3, 2, 'Blessing Chikafu', '+263770000003'),
 (4, 3, 'Thando Ncube',     '+263770000004'),
 (5, 3, 'Lloyd Ncube',      '+263770000005');

INSERT INTO transfers (id, customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
 (1,  1, 1,  100.00,  3.00,  103.00, 'PAID',      now() - interval '2 days'),
 (2,  1, 1,   50.00,  2.00,   52.00, 'PAID',      now() - interval '5 hours'),
 (3,  1, 2,  200.00,  6.00,  206.00, 'PENDING',   now() - interval '3 hours'),
 (4,  1, 2,   20.00,  2.00,   22.00, 'CANCELLED', now() - interval '40 days'),
 (5,  2, 3,  500.00, 15.00,  515.00, 'PAID',      now() - interval '1 day'),
 (6,  2, 3,   75.00,  2.25,   77.25, 'PENDING',   now() - interval '10 minutes'),
 (7,  2, 3, 1000.00, 30.00, 1030.00, 'FAILED',    now() - interval '6 hours'),
 (8,  3, 4,  300.00,  9.00,  309.00, 'PENDING',   now() - interval '26 hours'),
 (9,  3, 5,  150.00,  4.50,  154.50, 'PAID',      now() - interval '35 days'),
 (10, 3, 4,   10.00,  2.00,   12.00, 'PAID',      now() - interval '2 hours');

-- Because we inserted explicit ids, move the counters forward so the API's inserts don't clash
SELECT setval(pg_get_serial_sequence('customers',  'id'), (SELECT MAX(id) FROM customers));
SELECT setval(pg_get_serial_sequence('recipients', 'id'), (SELECT MAX(id) FROM recipients));
SELECT setval(pg_get_serial_sequence('transfers',  'id'), (SELECT MAX(id) FROM transfers));