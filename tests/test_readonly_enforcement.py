import asyncio
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from core.db import db_manager, ReadOnlySecurityViolation


async def run_readonly_security_tests():
    print("=" * 65)
    print("TESTING HARD-RULE READ-ONLY SECURITY ENFORCEMENT (MAKE / SC / MES)")
    print("=" * 65)

    await db_manager.connect()

    # 1. Verify read operation on MAKE (ERP) is allowed
    print("\n[1/9] Testing Read on MAKE (ERP) DB ...")
    doc = await db_manager.erp_db["quotes"].find_one()
    print(f"  [OK] Read on MAKE (ERP) succeeded (found={bool(doc)})")

    # 2. Verify read operation on SC is allowed
    print("\n[2/9] Testing Read on SC DB ...")
    supplier = await db_manager.sc_db["suppliercompanies"].find_one()
    print(f"  [OK] Read on SC succeeded (found={bool(supplier)})")

    # 3. Verify read operation on MES is allowed
    print("\n[3/9] Testing Read on MES DB ...")
    project = await db_manager.mes_db["pl_projects"].find_one()
    print(f"  [OK] Read on MES succeeded (found={bool(project)})")

    # 4. Test insert_one on SC DB is strictly BLOCKED
    print("\n[4/9] Testing insert_one on SC DB (MUST BE BLOCKED) ...")
    try:
        await db_manager.sc_db["suppliercompanies"].insert_one({"hack": True})
        raise AssertionError("SECURITY BREACH: insert_one was allowed on SC DB!")
    except ReadOnlySecurityViolation as e:
        print("  [OK] Blocked insert_one on SC DB:", str(e))

    # 5. Test update_one on MAKE (ERP) DB is strictly BLOCKED
    print("\n[5/9] Testing update_one on MAKE (ERP) DB (MUST BE BLOCKED) ...")
    try:
        await db_manager.erp_db["quotes"].update_one({}, {"$set": {"status": "tampered"}})
        raise AssertionError("SECURITY BREACH: update_one was allowed on ERP DB!")
    except ReadOnlySecurityViolation as e:
        print("  [OK] Blocked update_one on MAKE (ERP) DB:", str(e))

    # 6. Test insert_one and update_one on MES DB are strictly BLOCKED
    print("\n[6/9] Testing insert_one & update_one on MES DB (MUST BE BLOCKED) ...")
    for op_name, call_fn in [
        ("insert_one", lambda: db_manager.mes_db["pl_projects"].insert_one({"hack": True})),
        ("update_one", lambda: db_manager.mes_db["pl_ncrs"].update_one({}, {"$set": {"status": "tampered"}})),
    ]:
        try:
            await call_fn()
            raise AssertionError(f"SECURITY BREACH: {op_name} was allowed on MES DB!")
        except ReadOnlySecurityViolation as e:
            print(f"  [OK] Blocked {op_name} on MES DB:", str(e))

    # 7. Test delete_one on SC & MES DBs are strictly BLOCKED
    print("\n[7/9] Testing delete_one on SC & MES DBs (MUST BE BLOCKED) ...")
    for label, proxy, coll_name in [
        ("SC", db_manager.sc_db, "suppliercompanies"),
        ("MES", db_manager.mes_db, "pl_projects"),
    ]:
        try:
            await proxy[coll_name].delete_one({"_id": "test"})
            raise AssertionError(f"SECURITY BREACH: delete_one was allowed on {label} DB!")
        except ReadOnlySecurityViolation as e:
            print(f"  [OK] Blocked delete_one on {label} DB:", str(e))

    # 8. Test drop_collection & raw command on MAKE / SC / MES are strictly BLOCKED
    print("\n[8/9] Testing drop_collection & raw command on MAKE, SC & MES (MUST BE BLOCKED) ...")
    for label, proxy in [("MAKE", db_manager.erp_db), ("SC", db_manager.sc_db), ("MES", db_manager.mes_db)]:
        try:
            await proxy.drop_collection("test_coll")
            raise AssertionError(f"SECURITY BREACH: drop_collection allowed on {label}!")
        except ReadOnlySecurityViolation:
            pass
        try:
            await proxy.command({"ping": 1})
            raise AssertionError(f"SECURITY BREACH: command() allowed on {label}!")
        except ReadOnlySecurityViolation:
            pass
        print(f"  [OK] Blocked drop_collection & command() on {label} DB")

    # 9. Test synchronous read & write blocking across MAKE, SC, and MES
    print("\n[9/9] Testing synchronous ReadOnlyDatabaseProxy across MAKE, SC, and MES ...")
    for label, proxy, coll_name in [
        ("MAKE", db_manager.get_sync_erp_db(), "quotes"),
        ("SC", db_manager.get_sync_sc_db(), "suppliercompanies"),
        ("MES", db_manager.get_sync_mes_db(), "pl_projects"),
    ]:
        assert proxy[coll_name].count_documents({}) >= 0
        try:
            proxy[coll_name].insert_one({"hack": True})
            raise AssertionError(f"SECURITY BREACH: sync insert_one allowed on {label}!")
        except ReadOnlySecurityViolation:
            print(f"  [OK] Sync read allowed & insert_one blocked on {label} ({proxy.name})")

    await db_manager.disconnect()
    print("\n" + "=" * 65)
    print("ALL 9 READ-ONLY SECURITY CHECKS ACROSS MAKE, SC, AND MES PASSED!")
    print("=" * 65)


if __name__ == "__main__":
    asyncio.run(run_readonly_security_tests())
