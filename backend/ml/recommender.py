"""
Recommendation engine adapted for project-level features.
Ported from root recommendation_engine.py.
"""


class ProjectRecommendationEngine:
    """Generate actionable recommendations based on project metrics."""

    def generate_recommendations(self, project_dict: dict, predicted_delay: float) -> list:
        """
        project_dict: raw project fields dict
        Returns list of recommendation strings.
        """
        recommendations = []

        progress_gap = project_dict.get('planned_progress', 0) - project_dict.get('actual_progress', 0)
        total = max(1, project_dict.get('total_workforce', 1))
        available = project_dict.get('available_workforce', total)
        workforce_ratio = available / total
        equip = project_dict.get('equipment_availability', 100)
        material = project_dict.get('material_availability', 100)
        weather = project_dict.get('weather_condition', 'Good')

        # Progress-based advice
        if progress_gap > 15:
            recommendations.append(
                f"Progress is {progress_gap:.1f}% behind schedule — critical. "
                "Consider re-baselining the schedule and deploying surge resources."
            )
        elif progress_gap > 5:
            recommendations.append(
                f"Progress is {progress_gap:.1f}% behind schedule. "
                "Consider adding resources to critical path tasks."
            )

        # Workforce advice
        if workforce_ratio < 0.6:
            recommendations.append(
                f"Workforce availability is critically low ({workforce_ratio*100:.0f}%). "
                "Deploy additional workers or sub-contractors immediately."
            )
        elif workforce_ratio < 0.8:
            recommendations.append(
                f"Workforce availability is below optimal ({workforce_ratio*100:.0f}%). "
                "Optimize shift scheduling and recruit additional labor."
            )

        # Equipment advice
        if equip < 60:
            recommendations.append(
                f"Equipment availability is critically low ({equip:.0f}%). "
                "Procure rental equipment and fast-track maintenance schedules."
            )
        elif equip < 75:
            recommendations.append(
                f"Equipment availability is low ({equip:.0f}%). "
                "Schedule preventive maintenance and ensure backup equipment is ready."
            )

        # Material advice
        if material < 60:
            recommendations.append(
                f"Material availability is critically low ({material:.0f}%). "
                "Expedite deliveries and identify alternative suppliers."
            )
        elif material < 75:
            recommendations.append(
                f"Material supply is below optimal ({material:.0f}%). "
                "Review procurement schedule and ensure buffer stock."
            )

        # Weather advice
        if weather == 'Poor':
            recommendations.append(
                "Poor weather conditions are impacting the project. "
                "Adjust schedule, implement temporary shelters, and plan indoor activities."
            )
        elif weather == 'Fair':
            recommendations.append(
                "Weather conditions are fair. Monitor forecasts and prepare contingency plans."
            )

        # Delay severity advice
        if predicted_delay > 10:
            recommendations.append(
                f"Predicted delay of {predicted_delay:.1f} days is severe. "
                "Escalate to senior management and conduct a formal recovery plan review."
            )
        elif predicted_delay > 5:
            recommendations.append(
                f"Predicted delay of {predicted_delay:.1f} days requires immediate attention. "
                "Review critical path and identify acceleration opportunities."
            )

        if not recommendations:
            recommendations.append(
                "Project is performing well. Continue monitoring key indicators "
                "and maintain current workflow efficiency."
            )

        return recommendations
