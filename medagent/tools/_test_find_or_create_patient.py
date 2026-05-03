"""Step 3 multi-case test for find_or_create_patient.

Cases: insert / idempotent / partial / backfill / phone-reject / cnic-reject / age-reject.
"""

from __future__ import annotations

import asyncio

import asyncpg
import os
from dotenv import find_dotenv, load_dotenv

from medagent.tools.find_or_create_patient import find_or_create_patient

load_dotenv(find_dotenv())


async def _count() -> int:
    conn = await asyncpg.connect(os.environ["DATABASE_URL"])
    try:
        return await conn.fetchval(
            f"SELECT count(*) FROM {os.getenv('DB_SCHEMA','medagent')}.patients"
        )
    finally:
        await conn.close()


def _expect_raises(label: str, fn, *args, **kwargs) -> None:
    try:
        asyncio.get_event_loop().run_until_complete(fn(*args, **kwargs))
        print(f"  [{label}] FAIL — expected ValueError, got success")
    except ValueError as e:
        print(f"  [{label}] OK  — rejected: {e}")
    except Exception as e:
        print(f"  [{label}] FAIL — wrong exception: {type(e).__name__}: {e}")


async def _happy() -> None:
    print("--- happy paths ---")
    r1 = await find_or_create_patient(
        phone="+923009998877", name="Ali", cnic="12345-1234567-1", area="F-7"
    )
    print(f"  [1 new]      is_new={r1['is_new']}  name={r1['name']}  area={r1['area']}")
    r2 = await find_or_create_patient(
        phone="+923009998877", name="IMPOSTOR", cnic=None, area="G-9"
    )
    print(f"  [2 same]     is_new={r2['is_new']}  name={r2['name']}  area={r2['area']}  (name preserved)")
    r3 = await find_or_create_patient(phone="+923007770011", area="I-8")
    print(f"  [3 partial]  is_new={r3['is_new']}  name={r3['name']}  area={r3['area']}")
    r4 = await find_or_create_patient(
        phone="+923007770011", name="Sara", cnic="99999-9999999-9"
    )
    print(f"  [4 backfill] is_new={r4['is_new']}  name={r4['name']}  cnic={r4['cnic']}")


async def _validation() -> None:
    print("--- validation rejects (no DB write) ---")
    n_before = await _count()
    print(f"  count before rejects: {n_before}")
    for label, kwargs in [
        ("bad phone",    dict(phone="abc")),
        ("phone no +",   dict(phone="923001112222")),
        ("bad cnic",     dict(phone="+923001112222", cnic="123")),
        ("empty name",   dict(phone="+923001112223", name="   ")),
        ("bad age",      dict(phone="+923001112224", age=999)),
    ]:
        try:
            await find_or_create_patient(**kwargs)
            print(f"  [{label}] FAIL — expected ValueError, got success")
        except ValueError as e:
            print(f"  [{label}] OK  — {e}")
        except Exception as e:
            print(f"  [{label}] FAIL — wrong exception: {type(e).__name__}: {e}")
    n_after = await _count()
    print(f"  count after  rejects: {n_after}  (should equal before)")


async def main() -> None:
    await _happy()
    print()
    await _validation()


if __name__ == "__main__":
    asyncio.run(main())
