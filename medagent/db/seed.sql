-- v2 seed: 5 Islamabad doctors + schedules + 4 first_aid protocols.
-- 0 patients, 0 cases at start (populated by the agent flow).

-- ── doctors ──────────────────────────────────────────────────────────
-- All demo doctors share password 'demo1234' (argon2id hashed).
-- All demo doctors share one Discord user ID for the demo (the developer's account)
-- so every alert lands somewhere visible. Replace per-doctor in production.
INSERT INTO medagent.doctors
  (name, specialty, city, area, phone, whatsapp_id, email, password_hash, discord_user_id, rating) VALUES
  ('Dr. Ahmed Khan',   'cardiology', 'Islamabad', 'F-7', '+923001112233', '923001112233',
    'ahmed.khan@medagent.test',
    '$argon2id$v=19$m=65536,t=3,p=4$Owub0jrQ2yh3ZHnaztDdXA$mUEYjHNTJroi2Xmd5IoHHr+8qjkBioQ+PK1ghnoXajM',
    '1465038345410445484', 4.9),
  ('Dr. Sara Malik',   'cardiology', 'Islamabad', 'G-9', '+923002223344', '923002223344',
    'sara.malik@medagent.test',
    '$argon2id$v=19$m=65536,t=3,p=4$Owub0jrQ2yh3ZHnaztDdXA$mUEYjHNTJroi2Xmd5IoHHr+8qjkBioQ+PK1ghnoXajM',
    '1465038345410445484', 4.8),
  ('Dr. Bilal Ahmed',  'trauma',     'Islamabad', 'F-8', '+923003334455', '923003334455',
    'bilal.ahmed@medagent.test',
    '$argon2id$v=19$m=65536,t=3,p=4$Owub0jrQ2yh3ZHnaztDdXA$mUEYjHNTJroi2Xmd5IoHHr+8qjkBioQ+PK1ghnoXajM',
    '1465038345410445484', 4.7),
  ('Dr. Ayesha Riaz',  'neuro',      'Islamabad', 'I-8', '+923004445566', '923004445566',
    'ayesha.riaz@medagent.test',
    '$argon2id$v=19$m=65536,t=3,p=4$Owub0jrQ2yh3ZHnaztDdXA$mUEYjHNTJroi2Xmd5IoHHr+8qjkBioQ+PK1ghnoXajM',
    '1465038345410445484', 4.8),
  ('Dr. Imran Yusuf',  'general',    'Islamabad', 'E-7', '+923005556677', '923005556677',
    'imran.yusuf@medagent.test',
    '$argon2id$v=19$m=65536,t=3,p=4$Owub0jrQ2yh3ZHnaztDdXA$mUEYjHNTJroi2Xmd5IoHHr+8qjkBioQ+PK1ghnoXajM',
    '1465038345410445484', 4.6);

-- ── doctor_schedules ─────────────────────────────────────────────────
-- Dr. Ahmed Khan: 24/7 every day (so demo always finds a cardiologist).
-- Other 4 doctors: Mon–Fri (day_of_week 1..5), 09:00–21:00.
INSERT INTO medagent.doctor_schedules (doctor_id, day_of_week, start_time, end_time)
SELECT d.id, dow, '00:00'::time, '23:59'::time
  FROM medagent.doctors d
  CROSS JOIN generate_series(0, 6) AS dow
 WHERE d.name = 'Dr. Ahmed Khan';

INSERT INTO medagent.doctor_schedules (doctor_id, day_of_week, start_time, end_time)
SELECT d.id, dow, '09:00'::time, '21:00'::time
  FROM medagent.doctors d
  CROSS JOIN generate_series(1, 5) AS dow
 WHERE d.name <> 'Dr. Ahmed Khan';

-- ── first_aid_protocols ──────────────────────────────────────────────
INSERT INTO medagent.first_aid_protocols (emergency_type, instructions) VALUES
  ('cardiac',
   '1. Help the patient sit upright in a comfortable position.
2. Loosen any tight clothing around the chest, neck and waist.
3. Do NOT give food, water, or any medication.
4. Keep them calm and still — minimise physical exertion.
5. If they become unresponsive and you are CPR-trained, prepare to begin CPR.
A cardiac specialist is being contacted now.'),

  ('trauma',
   '1. Do NOT move the patient unnecessarily — protect the spine.
2. Apply firm, gentle pressure with a clean cloth to any visible bleeding.
3. Keep them warm with a blanket or jacket; shock can develop quickly.
4. If a limb is injured, do not attempt to straighten or splint it.
5. Stay with the patient and reassure them.
A trauma doctor is being contacted now.'),

  ('neuro',
   '1. Lay the patient on their side (recovery position) to protect the airway.
2. If they are conscious, ask them to smile, raise both arms, and say a sentence (FAST check).
3. Note the time symptoms started — this is critical for the doctor.
4. Do NOT give food, water, or medication; swallowing may be impaired.
5. Loosen clothing around the neck.
A neurology doctor is being contacted now.'),

  ('general',
   '1. Help the patient into a comfortable position — sitting or lying down as they prefer.
2. Offer small sips of water unless they feel nauseous.
3. Note any medications they have already taken today.
4. Monitor their breathing and consciousness; if either changes, treat as urgent.
5. Reassure them — anxiety often worsens symptoms.
A doctor is being contacted now.');
