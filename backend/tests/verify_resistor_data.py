#!/usr/bin/env python3
"""
Verify resistor style data corrections in MongoDB.

Checks:
1. RC_RCR has correct formula and πR ranges
2. RL_RLR has correct formula and πR ranges  
3. RN has correct formula and πR ranges
4. All have correct πE and πQ values
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from infrastructure.database.common.mongo_connection import get_mongo_db_sync
from infrastructure.database.mil217f.schemas import CollectionNames

def verify_style(db, style_code, expected_data):
    """Verify a style has correct data"""
    print(f"\n{'='*70}")
    print(f"Verifying: {style_code}")
    print(f"{'='*70}")
    
    style = db[CollectionNames.STYLES].find_one({'style_code': style_code})
    
    if not style:
        print(f"❌ Style {style_code} not found in MongoDB!")
        return False
    
    all_good = True
    
    # Check lambda_b formula
    lambda_b_step = next((s for s in style['calculation_pipeline'] if s['name'] == 'lambda_b'), None)
    if lambda_b_step:
        actual_formula = lambda_b_step['formula']
        expected_formula = expected_data['lambda_b_formula']
        
        if actual_formula == expected_formula:
            print(f"✅ Lambda_b formula: CORRECT")
        else:
            print(f"❌ Lambda_b formula: INCORRECT")
            print(f"   Expected: {expected_formula}")
            print(f"   Actual:   {actual_formula}")
            all_good = False
    
    # Check πR ranges
    pi_r_step = next((s for s in style['calculation_pipeline'] if s['name'] == 'pi_R'), None)
    if pi_r_step:
        lookup_table = pi_r_step['lookup_table']
        expected_ranges = expected_data['pi_R_ranges']
        
        print(f"\n📊 Resistance Factor (πR) Ranges:")
        for i, (expected, actual) in enumerate(zip(expected_ranges, lookup_table)):
            match = (
                expected['min'] == actual['min'] and 
                expected['max'] == actual['max'] and 
                expected['value'] == actual['value']
            )
            
            status = "✅" if match else "❌"
            print(f"  {status} Range {i+1}: {actual['min']:>10.0f} - {actual['max']:>12.0e} Ω → πR = {actual['value']}")
            
            if not match:
                print(f"      Expected: {expected['min']:>10.0f} - {expected['max']:>12.0e} Ω → πR = {expected['value']}")
                all_good = False
        
        # Check we have 4 ranges
        if len(lookup_table) == 4:
            print(f"  ✅ All 4 ranges present (including >10MΩ)")
        else:
            print(f"  ❌ Only {len(lookup_table)} ranges found, expected 4")
            all_good = False
    
    # Check πQ has MIL-SPEC values
    pi_q_step = next((s for s in style['calculation_pipeline'] if s['name'] == 'pi_Q'), None)
    if pi_q_step:
        lookup_table = pi_q_step['lookup_table']
        expected_mil_spec = expected_data.get('pi_Q_mil_spec')
        
        if expected_mil_spec:
            if expected_mil_spec in lookup_table:
                print(f"\n✅ πQ has {expected_mil_spec} = {lookup_table[expected_mil_spec]}")
            else:
                print(f"\n❌ πQ missing {expected_mil_spec}")
                all_good = False
    
    # Check πE has CL value
    pi_e_step = next((s for s in style['calculation_pipeline'] if s['name'] == 'pi_E'), None)
    if pi_e_step:
        lookup_table = pi_e_step['lookup_table']
        expected_cl = expected_data['pi_E_CL']
        
        if 'CL' in lookup_table:
            if lookup_table['CL'] == expected_cl:
                print(f"✅ πE has CL = {lookup_table['CL']}")
            else:
                print(f"❌ πE CL value incorrect: {lookup_table['CL']} (expected {expected_cl})")
                all_good = False
        else:
            print(f"❌ πE missing CL environment")
            all_good = False
    
    if all_good:
        print(f"\n🎉 {style_code}: ALL CHECKS PASSED!")
    else:
        print(f"\n⚠️  {style_code}: SOME CHECKS FAILED")
    
    return all_good


def main():
    """Run verification"""
    print("="*70)
    print("MIL-HDBK-217F Resistor Style Data Verification")
    print("="*70)
    
    db = get_mongo_db_sync()
    
    # Expected data for each style
    rc_rcr_expected = {
        'lambda_b_formula': '4.5e-9 * exp(12 * ((T + 273) / 343)) * exp((S / 0.6) * ((T + 273) / 273))',
        'pi_R_ranges': [
            {'min': 0, 'max': 100000, 'value': 1.0},
            {'min': 100000, 'max': 1000000, 'value': 1.1},
            {'min': 1000000, 'max': 10000000, 'value': 1.6},
            {'min': 10000000, 'max': 1e15, 'value': 2.5}
        ],
        'pi_Q_mil_spec': 'MIL-R-11',
        'pi_E_CL': 490
    }
    
    rl_rlr_expected = {
        'lambda_b_formula': '3.25e-4 * exp(((T + 273) / 343) ** 3) * exp(S * ((T + 273) / 273))',
        'pi_R_ranges': [
            {'min': 0, 'max': 100000, 'value': 1.0},
            {'min': 100000, 'max': 1000000, 'value': 1.1},
            {'min': 1000000, 'max': 10000000, 'value': 1.6},
            {'min': 10000000, 'max': 1e15, 'value': 2.5}
        ],
        'pi_Q_mil_spec': 'MIL-R-22684',
        'pi_E_CL': 510
    }
    
    rn_expected = {
        'lambda_b_formula': '5e-5 * exp(3.5 * ((T + 273) / 398)) * exp(S * ((T + 273) / 273))',
        'pi_R_ranges': [
            {'min': 0, 'max': 100000, 'value': 1.0},
            {'min': 100000, 'max': 1000000, 'value': 1.1},
            {'min': 1000000, 'max': 10000000, 'value': 1.6},
            {'min': 10000000, 'max': 1e15, 'value': 2.5}
        ],
        'pi_Q_mil_spec': 'MIL-R-10509',
        'pi_E_CL': 510
    }
    
    # Verify each style
    results = {
        'RC_RCR': verify_style(db, 'RC_RCR', rc_rcr_expected),
        'RL_RLR': verify_style(db, 'RL_RLR', rl_rlr_expected),
        'RN': verify_style(db, 'RN', rn_expected)
    }
    
    # Summary
    print(f"\n{'='*70}")
    print("VERIFICATION SUMMARY")
    print(f"{'='*70}")
    
    for style_code, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {style_code:15s}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print(f"\n🎉 ALL STYLES VERIFIED SUCCESSFULLY!")
    else:
        print(f"\n⚠️  SOME STYLES NEED CORRECTIONS")
        print("\nRe-run seeding:")
        print("  python -m infrastructure.database.seeds.seed_resistor_styles_mongodb")
    
    print(f"{'='*70}\n")
    
    return all_passed


if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)
    
    success = main()
    sys.exit(0 if success else 1)