BEGIN;
CREATE TABLE IF NOT EXISTS app_user
(
    user_id      INTEGER PRIMARY KEY,
    given_name   VARCHAR(100) NOT NULL,
    surname      VARCHAR(100) NOT NULL,
    email        VARCHAR(255) NOT NULL UNIQUE,
    affiliation  VARCHAR(255),
    country      VARCHAR(100),
    phone_number VARCHAR(50)
);

INSERT INTO app_user (user_id, given_name, surname, email, affiliation, country, phone_number)
VALUES (1, 'Amina', 'Aminova', 'amina.aminova@example.com', 'Astana IT University', 'Kazakhstan', '+77011110001'),
       (2, 'Arman', 'Armanov', 'arman.armanov@example.com', 'Nazarbayev University', 'Kazakhstan', '+77011110002'),
       (3, 'Dana', 'Nurpeisova', 'dana.nurpeisova@example.com', 'KBTU', 'Kazakhstan', '+77011110003'),
       (4, 'Lukas', 'Weber', 'lukas.weber@example.com', 'TU Wien', 'Austria', '+431588010004'),
       (5, 'Timur', 'Kassymov', 'timur.kassymov@example.com', 'Nazarbayev University', 'Kazakhstan', '+77011110005'),
       (6, 'Elena', 'Petrova', 'elena.petrova@example.com', 'ETH Zurich', 'Switzerland', '+41446320006'),
       (7, 'Sanzhar', 'Alimov', 'sanzhar.alimov@example.com', 'Astana IT University', 'Kazakhstan', '+77011110007'),
       (8, 'Kenji', 'Takahashi', 'kenji.takahashi@example.com', 'University of Tokyo', 'Japan', '+81358410008'),
       (9, 'Madina', 'Suleimenova', 'madina.suleimenova@example.com', 'Nazarbayev University', 'Kazakhstan',
        '+77011110009'),
       (10, 'Clara', 'Lindqvist', 'clara.lindqvist@example.com', 'KTH Royal Institute', 'Sweden', '+4687900010'),
       (11, 'Marat', 'Ospanov', 'marat.ospanov@example.com', 'ENU', 'Kazakhstan', '+77011110011'),
       (12, 'Hannah', 'Becker', 'hannah.becker@example.com', 'LMU Munich', 'Germany', '+498921800012');

INSERT INTO author (author_id, orcid) VALUES
                                          (1,  '0000-0001-1111-0001'),
                                          (2,  '0000-0001-1111-0002'),
                                          (3,  '0000-0001-1111-0003'),
                                          (4,  NULL),
                                          (9,  '0000-0001-1111-0009'),
                                          (10, NULL),
                                          (11, '0000-0001-1111-0011'),
                                          (12, '0000-0001-1111-0012');

INSERT INTO author_research_area (author_id, area_label) VALUES
                                                             (1,  'Natural Language Processing'),
                                                             (1,  'Graph Machine Learning'),
                                                             (2,  'Machine Learning'),
                                                             (2,  'Cloud Computing'),
                                                             (3,  'Machine Learning'),
                                                             (3,  'Healthcare AI'),
                                                             (4,  'Database Internals'),
                                                             (4,  'Microservices'),
                                                             (9,  'Reinforcement Learning'),
                                                             (10, 'Data Engineering'),
                                                             (11, 'Distributed Databases'),
                                                             (12, 'Consensus Protocols');

INSERT INTO reviewer (reviewer_id, years_experience) VALUES
                                                         (5,  8),
                                                         (6,  6),
                                                         (7,  4),
                                                         (8,  5),
                                                         (9,  5),
                                                         (10, 2),
                                                         (11, 7),
                                                         (12, 3);

INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES
                                                             (5,  'Databases'),
                                                             (5,  'Data Warehousing'),
                                                             (6,  'Distributed Systems'),
                                                             (6,  'Cloud Architecture'),
                                                             (7,  'Databases'),
                                                             (7,  'Quantum Algorithms'),
                                                             (8,  'Software Engineering'),
                                                             (9,  'Machine Learning'),
                                                             (9,  'Artificial Intelligence'),
                                                             (10, 'Databases'),
                                                             (11, 'Databases'),
                                                             (11, 'Transaction Processing'),
                                                             (12, 'Distributed Systems');

INSERT INTO conference (conference_id, name, acronym, description, city, country, start_date, end_date, submission_deadline, review_deadline) VALUES
                                                                                                                                                  (1, 'Central Asian International Conference on AI & Data', 'CAICAD2026', 'Annual conference on AI, data engineering, and emerging computing in Central Asia.', 'Astana', 'Kazakhstan', '2026-10-15', '2026-10-17', '2026-08-01', '2026-09-01'),
                                                                                                                                                  (2, 'European Symposium on Database & Distributed Systems',  'ESDDS2026',  'Flagship forum for database engines, storage systems, and distributed consensus.',   'Vienna', 'Austria',    '2026-11-10', '2026-11-12', '2026-08-15', '2026-09-15'),
                                                                                                                                                  (3, 'Pacific Rim Software Engineering Forum',              'PRSEF2026',  'Workshop and conference on modern software architecture and verification.',        'Tokyo',  'Japan',      '2026-12-05', '2026-12-07', '2026-09-10', '2026-10-10');

INSERT INTO conference_host (conference_id, host_name) VALUES
                                                           (1, 'Nazarbayev University'),
                                                           (1, 'Astana IT University'),
                                                           (2, 'TU Wien'),
                                                           (3, 'University of Tokyo');

INSERT INTO conference_reviewer (conference_id, reviewer_id) VALUES
                                                                 (1, 5),
                                                                 (1, 6),
                                                                 (1, 7),
                                                                 (1, 9),
                                                                 (1, 10),
                                                                 (2, 6),
                                                                 (2, 9),
                                                                 (2, 10),
                                                                 (2, 11),
                                                                 (2, 12),
                                                                 (3, 8),
                                                                 (3, 11);

INSERT INTO track (track_id, conference_id, name, description, research_area, coordinator_id) VALUES
                                                                                                  (1, 1, 'Artificial Intelligence & Machine Learning', 'Applied and theoretical ML research.',          'Machine Learning',      9),
                                                                                                  (2, 1, 'Data Engineering & Databases',             'Modern data pipelines, storage, and indexing.', 'Databases',             5),
                                                                                                  (3, 1, 'Quantum Computing',                        'Quantum algorithms and simulation.',            'Quantum Computing',     7),
                                                                                                  (4, 2, 'Database Systems',                         'Query optimization, indexing, and transactions.','Databases',            11),
                                                                                                  (5, 2, 'Cloud & Distributed Systems',              'Fault-tolerant distributed infrastructure.',    'Distributed Systems',   6),
                                                                                                  (6, 3, 'Software Architecture',                    'Modular design and formal verification.',       'Software Engineering',  8);

INSERT INTO conference_session (session_id, conference_id, title, session_date, start_time, end_time, room_label, chair_id) VALUES
                                                                                                                                (1, 1, 'AI Applications & NLP',        '2026-10-15', '10:00:00', '12:00:00', 'Astana Hall A',  9),
                                                                                                                                (2, 1, 'Modern Data Pipelines',        '2026-10-16', '14:00:00', '16:00:00', 'Astana Hall B',  5),
                                                                                                                                (3, 1, 'Late-Breaking Posters Astana', '2026-10-17', '09:30:00', '11:00:00', 'Foyer Room 1',   7),
                                                                                                                                (4, 2, 'Query Optimization & Storage', '2026-11-10', '10:30:00', '12:30:00', 'Vienna Room 101',11),
                                                                                                                                (5, 2, 'Evening Demo Showcase',        '2026-11-11', '17:00:00', '18:30:00', 'Vienna Atrium',  12);

INSERT INTO paper (paper_id, track_id, title, abstract, submission_date, status, session_id) VALUES
                                                                                                 (1,  1, 'Scalable Machine Learning for Steppe Climate Forecasting', 'We propose a scalable Machine Learning pipeline for seasonal climate prediction across Central Asia.', '2026-07-15', 'accepted',     1),
                                                                                                 (2,  1, 'Transformer Models on Low-Resource Turkic Corpora',        'This paper evaluates multilingual transformer architectures on Kazakh and Kyrgyz text benchmarks.',       '2026-07-18', 'accepted',     1),
                                                                                                 (3,  2, 'Adaptive Indexing in Distributed Column Stores',           'We introduce a self-tuning secondary index layout for high-throughput analytical workloads.',         '2026-07-20', 'accepted',     2),
                                                                                                 (4,  4, 'Lock-Free B-Tree Concurrency Control',                     'An optimistic latch-free B-Tree variant reducing tail latency under contended OLTP workloads.',        '2026-08-02', 'accepted',     4),
                                                                                                 (5,  2, 'Streaming ETL Benchmarks on Cloud Object Storage',         'We benchmark micro-batch and continuous streaming ingestion engines over S3-compatible storage.',       '2026-07-22', 'accepted',     NULL),
                                                                                                 (6,  5, 'Byzantine Fault Tolerance at Edge Scale',                  'A lightweight consensus protocol tailored for geo-distributed edge clusters with variable latency.',   '2026-08-05', 'accepted',     NULL),
                                                                                                 (7,  1, 'Heuristic Pruning in Deep Reinforcement Learning',          'We analyze action-space pruning strategies to accelerate policy convergence in sparse-reward tasks.',   '2026-07-25', 'rejected',     NULL),
                                                                                                 (8,  4, 'Legacy XML Storage Engines Revisited',                     'A retrospective performance comparison of native XML indexing against JSONB document stores.',        '2026-08-08', 'rejected',     NULL),
                                                                                                 (9,  1, 'Federated machine learning for Healthcare Telemetry',      'Privacy-preserving federated machine learning across hospital wearable sensor networks.',               '2026-07-28', 'under review', NULL),
                                                                                                 (10, 5, 'Zero-Copy Serialization Across Microservices',             'Reducing RPC serialization overhead in polyglot microservice meshes using shared memory buffers.',     '2026-08-12', 'submitted',    NULL),
                                                                                                 (11, 1, 'Preliminary Notes on Graph Neural Embeddings',             'Early experimental results on inductive node embeddings for citation networks.',                        '2026-07-10', 'withdrawn',    NULL),
                                                                                                 (12, 2, 'Draft Survey on Time-Series Compression',                  'A comparative overview of delta-of-delta and XOR floating-point compression algorithms.',               '2026-07-12', 'withdrawn',    NULL);

INSERT INTO paper_keyword (paper_id, keyword) VALUES
                                                  (1,  'machine learning'),
                                                  (1,  'climate modeling'),
                                                  (2,  'NLP'),
                                                  (2,  'transformers'),
                                                  (3,  'indexing'),
                                                  (3,  'column stores'),
                                                  (4,  'B-tree'),
                                                  (4,  'concurrency control'),
                                                  (5,  'streaming ETL'),
                                                  (6,  'consensus'),
                                                  (7,  'reinforcement learning'),
                                                  (8,  'XML databases'),
                                                  (9,  'federated learning'),
                                                  (10, 'serialization'),
                                                  (11, 'graph neural networks'),
                                                  (12, 'time-series');

INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding) VALUES
                                                                                      (1,  2,  1, TRUE),
                                                                                      (1,  3,  2, FALSE),
                                                                                      (1,  9,  3, FALSE),
                                                                                      (2,  3,  1, TRUE),
                                                                                      (2,  1,  2, FALSE),
                                                                                      (3,  10, 1, TRUE),
                                                                                      (3,  11, 2, FALSE),
                                                                                      (4,  4,  1, TRUE),
                                                                                      (4,  12, 2, FALSE),
                                                                                      (5,  2,  1, TRUE),
                                                                                      (6,  12, 1, TRUE),
                                                                                      (6,  4,  2, FALSE),
                                                                                      (7,  9,  1, TRUE),
                                                                                      (8,  11, 1, TRUE),
                                                                                      (9,  3,  1, TRUE),
                                                                                      (10, 4,  1, TRUE),
                                                                                      (11, 1,  1, TRUE),
                                                                                      (11, 2,  2, FALSE),
                                                                                      (12, 1,  1, TRUE);

INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note) VALUES
                                                                                              (1,  1, '/storage/papers/1/v1.pdf', '2026-07-15 10:15:00', 'Initial submission'),
                                                                                              (1,  2, '/storage/papers/1/v2.pdf', '2026-07-29 16:40:00', 'Added cross-validation metrics'),
                                                                                              (1,  4, '/storage/papers/1/v4.pdf', '2026-09-10 11:05:00', 'Camera-ready revision after reviewer feedback'),
                                                                                              (2,  1, '/storage/papers/2/v1.pdf', '2026-07-18 09:00:00', 'Initial submission'),
                                                                                              (2,  2, '/storage/papers/2/v2.pdf', '2026-09-12 14:20:00', 'Camera-ready version'),
                                                                                              (3,  1, '/storage/papers/3/v1.pdf', '2026-07-20 18:30:00', 'Initial submission'),
                                                                                              (3,  2, '/storage/papers/3/v2.pdf', '2026-09-14 09:45:00', 'Updated benchmark plots'),
                                                                                              (4,  1, '/storage/papers/4/v1.pdf', '2026-08-02 12:00:00', 'Initial submission'),
                                                                                              (5,  1, '/storage/papers/5/v1.pdf', '2026-07-22 15:10:00', NULL),
                                                                                              (6,  1, '/storage/papers/6/v1.pdf', '2026-08-05 17:55:00', 'Initial submission'),
                                                                                              (7,  1, '/storage/papers/7/v1.pdf', '2026-07-25 11:20:00', NULL),
                                                                                              (8,  1, '/storage/papers/8/v1.pdf', '2026-08-08 13:10:00', NULL),
                                                                                              (9,  1, '/storage/papers/9/v1.pdf', '2026-07-28 20:05:00', 'Initial submission'),
                                                                                              (10, 1, '/storage/papers/10/v1.pdf','2026-08-12 08:50:00', NULL),
                                                                                              (11, 1, '/storage/papers/11/v1.pdf','2026-07-10 14:00:00', 'Initial draft'),
                                                                                              (12, 1, '/storage/papers/12/v1.pdf','2026-07-12 16:30:00', 'Initial draft');

INSERT INTO review (review_id, paper_id, reviewer_id, overall_score, recommendation, comments_for_authors, confidential_comments, review_submission_date) VALUES
                                                                                                                                                              (1,  1,  5,  5, 'accept', 'Strong experimental validation and clear methodology.',           'Top paper candidate.', '2026-08-20'),
                                                                                                                                                              (2,  1,  6,  4, 'accept', 'Well-written paper; minor clarification needed on dataset split.', NULL,                   '2026-08-22'),
                                                                                                                                                              (3,  2,  5,  5, 'accept', 'Valuable benchmark contribution for Turkic NLP.',                  'Solid accept.',        '2026-08-21'),
                                                                                                                                                              (4,  2,  7,  4, 'accept', 'Clear ablations and reproducible training setup.',                 NULL,                   '2026-08-24'),
                                                                                                                                                              (5,  3,  5,  5, 'accept', 'Impressive throughput improvements on skewed workloads.',          NULL,                   '2026-08-25'),
                                                                                                                                                              (6,  3,  7,  5, 'accept', 'Thorough evaluation and clean system architecture.',               'Recommend oral.',      '2026-08-26'),
                                                                                                                                                              (7,  4,  6,  4, 'accept', 'Rigorous correctness argument and low contention overhead.',       NULL,                   '2026-09-05'),
                                                                                                                                                              (8,  4,  11, 5, 'accept', 'Excellent concurrency benchmarks across core counts.',             NULL,                   '2026-09-07'),
                                                                                                                                                              (9,  5,  6,  4, 'accept', 'Practical cloud storage comparison with useful takeaways.',        NULL,                   '2026-08-27'),
                                                                                                                                                              (10, 7,  10, 2, 'reject', 'Baseline comparisons are missing recent RL pruning methods.',      'Needs major revision.','2026-08-28'),
                                                                                                                                                              (11, 8,  9,  2, 'reject', 'Limited novelty over existing document store benchmarks.',         NULL,                   '2026-09-08'),
                                                                                                                                                              (12, 11, 9,  3, 'reject', 'Incomplete evaluation section prior to withdrawal.',               NULL,                   '2026-08-19');

SELECT setval(pg_get_serial_sequence('app_user', 'user_id'),             (SELECT MAX(user_id) FROM app_user));
SELECT setval(pg_get_serial_sequence('conference', 'conference_id'),     (SELECT MAX(conference_id) FROM conference));
SELECT setval(pg_get_serial_sequence('track', 'track_id'),               (SELECT MAX(track_id) FROM track));
SELECT setval(pg_get_serial_sequence('conference_session', 'session_id'),(SELECT MAX(session_id) FROM conference_session));
SELECT setval(pg_get_serial_sequence('paper', 'paper_id'),               (SELECT MAX(paper_id) FROM paper));
SELECT setval(pg_get_serial_sequence('review', 'review_id'),             (SELECT MAX(review_id) FROM review));

COMMIT;