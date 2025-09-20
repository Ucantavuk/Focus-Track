import json

from datetime import timedelta

class UnifiedActivity:
    def __init__(self, name, label, duration):
        self.name = name
        self.label = label
        self.duration = duration  # in seconds

    def serialize(self):
        return {
            'name': self.name,
            'label': self.label,
            'duration_seconds': self.duration
        }


class CombinedActivityReader:
    def __init__(self, activity_file_path='activities.json'):
        self.activity_file_path = activity_file_path
        self.activities = []

    def read_all_activities(self):
        # Load JSON once
        with open(self.activity_file_path, 'r') as f:
            data = json.load(f)

        # Head tracking activities
        head_activities = []
        for activity in data.get("activities", []):
            if "label" in activity and "duration" in activity:
                head_activities.append(UnifiedActivity(
                    name=activity.get("name", ""),
                    label=activity.get("label", "unknown"),
                    duration=float(activity.get("duration", 0.0))
                ))

        # Web/app tracking activities
        web_activities = []
        for activity in data.get("activities", []):
            if "time_entries" in activity:
                total_seconds = 0
                for entry in activity["time_entries"]:
                    days = entry.get("days", 0)
                    hours = entry.get("hours", 0)
                    minutes = entry.get("minutes", 0)
                    seconds = entry.get("seconds", 0)
                    total = timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)
                    total_seconds += total.total_seconds()

                web_activities.append(UnifiedActivity(
                    name=activity.get("name", ""),
                    label="unknown",  # web aktivitelerinde label yok
                    duration=total_seconds
                ))

        self.activities = head_activities + web_activities

    def get_total_duration(self):
        return sum(activity.duration for activity in self.activities)

    def get_all_serialized(self):
        return [activity.serialize() for activity in self.activities]
