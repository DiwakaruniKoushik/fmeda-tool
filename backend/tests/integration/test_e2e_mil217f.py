# backend/tests/integration/test_e2e_mil217f.py

"""
End-to-End Integration Test for MIL-HDBK-217F System

Tests the complete flow:
1. Create project
2. Create component (simulating netlist parse)
3. Configure component with MIL-217F
4. Calculate FIT
5. Verify PostgreSQL and MongoDB are synced
6. Test manual override
7. Test source toggling
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pytest
from uuid import uuid4
from sqlalchemy.orm import Session

from infrastructure.database.common.connection import db_manager
from infrastructure.database.common.mongo_connection import mongo_manager, get_mongo_db_sync
from infrastructure.database.mil217f.schemas import CollectionNames
from infrastructure.database.models import Project, Component
from domain.models.component import ComponentType
from domain.services.mil217f.mil217f_service import MIL217FService


@pytest.fixture(scope="function")
def clean_databases():
    """Clean both databases before each test"""
    # Clean PostgreSQL
    with db_manager.get_session() as db:
        db.query(Component).delete()
        db.query(Project).delete()
        db.commit()
    
    # Clean MongoDB
    mongo_db = get_mongo_db_sync()
    mongo_db[CollectionNames.COMPONENT_CALCULATIONS].delete_many({})
    mongo_db[CollectionNames.PROJECT_CONFIG].delete_many({})
    
    yield
    
    # Cleanup after test
    with db_manager.get_session() as db:
        db.query(Component).delete()
        db.query(Project).delete()
        db.commit()
    
    mongo_db[CollectionNames.COMPONENT_CALCULATIONS].delete_many({})
    mongo_db[CollectionNames.PROJECT_CONFIG].delete_many({})


@pytest.mark.asyncio
async def test_e2e_mil217f_calculation(clean_databases):
    """
    Test complete E2E flow for MIL-217F calculation.
    
    Simulates:
    1. Project created (from frontend)
    2. Netlist parsed → Component created (System 1)
    3. User configures component (System 2)
    4. FIT calculated and synced
    5. User sets manual override
    6. User toggles between calculated and manual
    """
    print("\n" + "="*70)
    print("E2E TEST: MIL-HDBK-217F Calculation Flow")
    print("="*70)
    
    # ========================================================================
    # Step 1: Create Project (simulates Setup Tab)
    # ========================================================================
    print("\n1️⃣  Creating project...")
    
    with db_manager.get_session() as db:
        project = Project(
            name="E2E Test Project",
            description="Testing MIL-217F integration",
            reliability_standard="MIL_HDBK_217F",
            mil217f_enabled=True,
            mil217f_environment='GB',  # Project default
            status="created"
        )
        db.add(project)
        db.commit()
        db.refresh(project)
        project_id = project.id
    
    print(f"   ✓ Project created: {project_id}")
    print(f"   ✓ Environment: GB (Ground Benign)")
    
    # ========================================================================
    # Step 2: Parse Netlist → Create Component (System 1)
    # ========================================================================
    print("\n2️⃣  Simulating netlist parse (System 1)...")
    
    with db_manager.get_session() as db:
        component = Component(
            project_id=project_id,
            name="R1",
            type=ComponentType.RESISTOR,
            value=10000,  # 10kΩ
            unit="Ω",
            nodes=["n1", "n2"],
            parameters={}
        )
        db.add(component)
        db.commit()
        db.refresh(component)
        component_id = component.id
    
    print(f"   ✓ Component created: R1 (10kΩ)")
    print(f"   ✓ Component ID: {component_id}")
    
    # ========================================================================
    # Step 3: Configure Component with MIL-217F (System 2)
    # ========================================================================
    print("\n3️⃣  Configuring component with MIL-217F...")
    
    with db_manager.get_session() as db:
        mongo_db = mongo_manager.get_database()
        service = MIL217FService(db, mongo_db)
        
        user_inputs = {
            'operating_temperature': 50,   # °C
            'operating_power': 0.1,        # W
            'rated_power': 0.25,           # W
            'quality': 'P'                 # Premium grade
            # environment comes from project
        }
        
        result = await service.configure_component(
            component_id=component_id,
            style_code='RC_RCR',
            user_inputs=user_inputs
        )
    
    assert result['success'] is True
    calculated_fit = result['fit_rate']
    
    print(f"   ✓ Style: RC_RCR (Fixed Composition)")
    print(f"   ✓ Operating: 0.1W @ 50°C, Rated: 0.25W")
    print(f"   ✓ Quality: Premium (P)")
    print(f"   ✓ Calculated FIT: {calculated_fit:.6e}")
    print(f"   ✓ Breakdown steps: {len(result['breakdown'])}")
    
    # ========================================================================
    # Step 4: Verify PostgreSQL has FIT
    # ========================================================================
    print("\n4️⃣  Verifying PostgreSQL sync...")
    
    with db_manager.get_session() as db:
        component = db.query(Component).filter(Component.id == component_id).first()
        assert component.fit_rate is not None
        assert float(component.fit_rate) == calculated_fit
        
        print(f"   ✓ PostgreSQL component.fit_rate = {component.fit_rate:.6e}")
        print(f"   ✓ Matches calculated FIT ✓")
    
    # ========================================================================
    # Step 5: Verify MongoDB has calculation state
    # ========================================================================
    print("\n5️⃣  Verifying MongoDB calculation state...")
    
    mongo_db_sync = get_mongo_db_sync()
    calc = mongo_db_sync[CollectionNames.COMPONENT_CALCULATIONS].find_one({
        'component_id': str(component_id)
    })
    
    assert calc is not None
    assert calc['style_code'] == 'RC_RCR'
    assert calc['fit_results']['calculated_fit'] == calculated_fit
    assert calc['fit_results']['source'] == 'calculated'
    assert 'calculation_timestamp' not in calc  # NO timestamp per architecture!
    
    print(f"   ✓ MongoDB has calculation state")
    print(f"   ✓ calculated_fit: {calc['fit_results']['calculated_fit']:.6e}")
    print(f"   ✓ source: {calc['fit_results']['source']}")
    print(f"   ✓ NO timestamp (correct!) ✓")
    
    # ========================================================================
    # Step 6: Set Manual FIT Override
    # ========================================================================
    print("\n6️⃣  Setting manual FIT override...")
    
    with db_manager.get_session() as db:
        mongo_db = mongo_manager.get_database()
        service = MIL217FService(db, mongo_db)
        
        manual_result = await service.set_manual_fit(
            component_id=component_id,
            manual_fit=0.0005,
            source_description="Conservative estimate from vendor"
        )
    
    assert manual_result['success'] is True
    assert manual_result['fit_rate'] == 0.0005
    assert manual_result['source'] == 'manual'
    
    print(f"   ✓ Manual FIT set: 0.0005")
    print(f"   ✓ Source: manual")
    
    # Verify PostgreSQL updated
    with db_manager.get_session() as db:
        component = db.query(Component).filter(Component.id == component_id).first()
        assert float(component.fit_rate) == 0.0005
        print(f"   ✓ PostgreSQL synced: fit_rate = {component.fit_rate}")
    
    # ========================================================================
    # Step 7: Toggle Back to Calculated
    # ========================================================================
    print("\n7️⃣  Toggling back to calculated FIT...")
    
    with db_manager.get_session() as db:
        mongo_db = mongo_manager.get_database()
        service = MIL217FService(db, mongo_db)
        
        toggle_result = await service.toggle_fit_source(
            component_id=component_id,
            source='calculated'
        )
    
    assert toggle_result['success'] is True
    assert toggle_result['source'] == 'calculated'
    assert toggle_result['fit_rate'] == calculated_fit  # Back to calculated!
    
    print(f"   ✓ Toggled to: calculated")
    print(f"   ✓ Active FIT: {toggle_result['fit_rate']:.6e}")
    
    # Verify PostgreSQL updated
    with db_manager.get_session() as db:
        component = db.query(Component).filter(Component.id == component_id).first()
        assert float(component.fit_rate) == calculated_fit
        print(f"   ✓ PostgreSQL synced: fit_rate = {component.fit_rate:.6e}")
    
    # ========================================================================
    # Step 8: Verify System 3 Can Read FIT
    # ========================================================================
    print("\n8️⃣  Verifying System 3 integration...")
    
    with db_manager.get_session() as db:
        # System 3 ONLY reads from PostgreSQL
        component = db.query(Component).filter(Component.id == component_id).first()
        
        # System 3 doesn't care about MongoDB!
        fit_for_fmeda = float(component.fit_rate)
        
        assert fit_for_fmeda is not None
        
        print(f"   ✓ System 3 reads FIT from PostgreSQL: {fit_for_fmeda:.6e}")
        print(f"   ✓ System 3 doesn't need MongoDB ✓")
    
    # ========================================================================
    # SUCCESS!
    # ========================================================================
    print("\n" + "="*70)
    print("🎉 E2E TEST PASSED - All Systems Integrated!")
    print("="*70)
    print("\n✅ System 1 (Netlist) → Component in PostgreSQL")
    print("✅ System 2 (Reliability) → FIT calculated via MongoDB")
    print("✅ PostgreSQL fit_rate synced (single source of truth)")
    print("✅ MongoDB stores calculation state (no timestamp)")
    print("✅ Manual override works")
    print("✅ Source toggling works")
    print("✅ System 3 can read FIT from PostgreSQL")
    print("="*70 + "\n")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_e2e_mil217f_calculation(None))