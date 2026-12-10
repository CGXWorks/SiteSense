class RecommendationEngine:
    def __init__(self, delay_model, data_processor):
        self.delay_model = delay_model
        self.processor = data_processor

    def generate_recommendations(self, current_input, predicted_delay):
        base_delay = self._predict_scenario(current_input)

        base_scenarios = {
            "workers_present": {"type": "add", "steps": [2, 5, 10, 20]},
            "equipment_count": {"type": "add", "steps": [1, 2, 4, 8]},
            "cement_used": {"type": "multiply", "steps": [1.05, 1.10, 1.20, 1.30]},
        }

        best_message = None
        max_reduction = 0

        for feature, config in base_scenarios.items():
            for step in config["steps"]:
                simulated_input = current_input.copy()

                if config["type"] == "multiply":
                    simulated_input[feature] *= step
                    action_msg = f"Increase {feature.replace('_', ' ')} by {int((step-1)*100)}%"
                else:
                    simulated_input[feature] += step
                    action_msg = f"Add {step} {feature.replace('_', ' ')}"

                sim_delay = self._predict_scenario(simulated_input)
                reduction = base_delay - sim_delay

                if reduction > max_reduction:
                    max_reduction = reduction
                    best_message = action_msg

        if not best_message:
            best_message = "No significant improvement possible with current adjustments."

        # ✅ Final Output
        result_payload = [
            f"{best_message} (Impact: -{max_reduction:.3f} days)"
        ]

        # 🔥 STATIC INTELLIGENT OPERATIONAL ADVICE
        result_payload.extend(self._generate_operational_advice(current_input, predicted_delay))

        return result_payload

    def _generate_operational_advice(self, current_input, predicted_delay):
        advice = ["\nOperational Advice:"]

        workers = current_input["workers_present"]
        weather = current_input["weather_factor"]

        # 🔥 Smart rule-based logic (instead of Gemini)
        if predicted_delay > 3:
            advice.append("• Deploy additional workers to critical construction zones")
            advice.append("• Increase material supply to avoid workflow interruptions")

        elif predicted_delay > 1:
            advice.append("• Optimize worker allocation across active tasks")
            advice.append("• Ensure timely material delivery and site coordination")

        else:
            advice.append("• Maintain current workflow efficiency and monitor progress")
            advice.append("• Prepare contingency resources for unexpected delays")

        # Weather-based suggestion
        if weather < 0.7:
            advice.append("• Adjust schedule to mitigate weather-related slowdowns")

        return advice

    def _predict_scenario(self, input_dict):
        scaled_df = self.processor.transform_input(input_dict)
        return self.delay_model.predict(scaled_df)[0]