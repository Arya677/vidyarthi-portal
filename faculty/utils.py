from collections import defaultdict

def build_timetable_dict(entries):
    timetable = defaultdict(dict)
    for entry in entries:
        timetable[entry.day][entry.period_number] = entry
    return timetable
