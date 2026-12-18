# IpswichRail QA Test Report

**Role:** UI / QA / Integration Lead  
**Date:** 18 December 2026

## 1. Testing Environment
- Python: 3.13
- Django: 5.2.20
- Application: IpswichRail

## 2. Manual Testing Results

| Test | Result |
|---|---|
| User registration | Passed |
| Password special characters | Passed |
| Train search | Passed |
| Train booking | Passed |
| View bookings | Passed |
| Cancel booking | Passed |

## 3. Automated Testing

Command:
python manage.py test -v 2

Result:
- Total tests: 13
- Passed: 13
- Failed: 0
- Errors: 0

## 4. Conclusion

The tested customer features worked successfully during
manual testing. All 13 automated Django tests passed.
