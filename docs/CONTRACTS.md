# TomatoGuard: Phase 0 Contracts

This file fixes the shared definitions. If something changes, change it here and in `src/config` first.

## 1. Spoilage classes (4-class configuration)

Insect Infestation is excluded. Use the `id` everywhere (ML labels, dataset CSV `label` column, MQTT, API, database, UI).

| id | Label | Recommended action |
|---|---|---|
| `normal_storage` | Normal Storage | Continue monitoring |
| `high_moisture_risk` | High Moisture Risk | Increase ventilation |
| `mold_growth` | Mold Growth | Inspect affected products |
| `fruit_decay` | Fruit Decay | Remove spoiled produce |

Actions follow proposal Section 3.7.6. Severity levels in `classes.ts` are UI design defaults, not validated thresholds. To change the class list later, edit `src/config/classes.ts` and the mock profiles in `src/data/mock/generator.ts`.

## 2. Proposal sections to update so the document matches this configuration

- **Abstract, Chapter 4, Appendix 3.14 and Table B.1** describe 4 *different* classes (Normal, Insect/Pest Risk, High Moisture Hazard, Rot Development). Replace them with the 4 classes above. Table B.1 sample counts are your decision (e.g. 4 x 250 = 1000 keeps the current total).
- **Section 3.7 and 3.7.6** list 5 classes and an Insect Infestation action; remove that class and its action.
- **Section 3.9 (Decision Support)** has "Thermal Hotspot: check for insect infestation". Reword it, e.g. around mold or decay hotspots.
- **Section 2.5 and the abstract** justify the thermal sensor mostly with insect studies. Section 3.3.6 also lists microbial growth, fruit respiration and mould colonies as heat sources, so the AMG8833 is still justified; add that argument and, if possible, literature on thermal imaging of fruit decay or mould.
- **Section 3.7.1** mentions "grain infestation" (the project is about tomatoes). Remove it.
- The feature vector differs between Sections 3.6, 3.7.2 and Appendix B (see `src/config/features.ts`).

## 3. Hardware and sampling (current configuration)

| Sensor | Measures | Reading fields |
|---|---|---|
| DHT11 | Air temperature and humidity | `temperature_c`, `humidity_rh` |
| MQ-135 | Response to various gases | `mq135_raw` (ADC counts) |
| MQ-9 | Response to CO and combustible gases | `mq9_raw` (ADC counts) |
| MLX90614 | Object temperature and sensor ambient temperature | `object_temp_c`, `mlx_ambient_c` |

- Sampling interval: **1 minute** (`src/config/sampling.ts`). The mock "Fast demo" switch (5 s) is for presentations only.
- The original proposal used DHT22, MQ-4 and the AMG8833 8x8 thermal array. These sensor sections of the proposal need updating (abstract, 2.5, 3.3.x, 3.6, 3.7.2, Algorithm 1, Table 3.1, budget, Table C.1, research gap).
- MQ sensors report raw signals until they are calibrated; no gas concentrations are shown.
- The MLX90614 gives one value for the surface it points at. There is no thermal image or hotspot location.

## 4. Naming and provenance rules
- JSON field names are `snake_case` in MQTT, REST, database and TypeScript types.
- Every reading and alert carries `data_source` (`mock` or `device`). Every prediction carries `source` (`mock_simulator` or `trained_model`) and `validated`.
- Mock data lives only in `src/data/mock`. Nothing there is experimental data.

## 5. MQTT topics and payloads (illustrative values)

| Topic | Publisher |
|---|---|
| `tomatoguard/storage/unitA/sensors` | ESP32 |
| `tomatoguard/storage/unitA/prediction` | Backend (or ESP32 if the model is embedded later) |
| `tomatoguard/storage/unitA/alerts` | Backend |
| `tomatoguard/storage/unitA/status` | ESP32 (Last Will: online/offline) |
| `tomatoguard/storage/unitA/config` | Backend to ESP32 |

```json
{ "schema_version": 1, "reading_id": "unitA-000123", "unit_id": "unitA",
  "device_id": "esp32-01", "timestamp": "2026-10-09T10:15:00Z", "seq": 123,
  "temperature_c": 18.4, "humidity_rh": 71, "mq135_raw": 912, "mq9_raw": 805,
  "object_temp_c": 18.6, "mlx_ambient_c": 18.5,
  "sensor_status": { "dht11": "ok", "mq135": "ok", "mq9": "ok", "mlx90614": "ok" },
  "data_source": "device" }
```

## 6. Model features (provisional, `src/config/features.ts`)
`temperature_c, humidity_rh, mq135_raw, mq9_raw, object_temp_c, mlx_ambient_c, object_minus_ambient_c`

## 7. Database tables (follows proposal Tables 3.2 to 3.6)
- `users`: id, name, email, password_hash, role
- `storage_units`: id, name, location, produce_type, owner_id, device_id
- `sensor_readings`: the reading fields above, `data_source`
- `ml_results`: id, reading_id, predicted_class, confidence, probabilities (JSON), feature_vector (JSON), model_version, source, validated
- `alerts`: alert fields in `src/types/index.ts`

## 8. Training dataset (CSV, for Phase 6)
Columns: the names in `FEATURE_NAMES` (in order), then `label` (one of the 4 class ids), plus `unit_id`, `timestamp`.
Split by whole experiment or batch, not randomly by row: neighbouring 1-minute readings are near-duplicates.
