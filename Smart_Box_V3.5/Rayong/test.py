import csv

with open('databroading.csv', newline='', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    print("Fields:", reader.fieldnames)
    ranges = list(reader)

def checkboxnumber(num):
    for r in ranges:
        # Now these keys must exist
        start = int(r['startid'])
        end   = int(r['endid'])
        if start <= num <= end:
            return int(r['id'])
    return None

print(checkboxnumber(45))
