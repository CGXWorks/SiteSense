import pandas as pd

class SiteSensePipeline:
    def __init__(self, data_processor, delay_model, risk_classifier, recommendation_engine, confidence_estimator):
        self.processor = data_processor
        self.delay_model = delay_model
        self.risk_classifier = risk_classifier
        self.recommender = recommendation_engine
        self.conf_estimator = confidence_estimator
        
    def generate_report(self, input_data, original_row=None):
        
        # Predict delay
        scaled_input = self.processor.transform_input(input_data)
        predicted_delay = self.delay_model.predict(scaled_input)[0]
        
        # Predict risk
        predicted_risk = self.risk_classifier.predict_risk(scaled_input)[0]
        
        # Get recommendations
        recommendations = self.recommender.generate_recommendations(input_data, predicted_delay)
        
        # Get confidence
        confidence = self.conf_estimator.estimate(predicted_delay)
        
        # Extract metadata
        floor_no = original_row.get('floor_no', 'N/A') if original_row else 'N/A'
        day_number = input_data.get('day_number', 'N/A')
        actual_prog = original_row.get('actual_progress', 'N/A') if original_row else 'N/A'
        prev_prog = input_data.get('previous_progress', '0.0')
        
        # Mock planned_progress
        planned_prog = "N/A"
        if actual_prog != 'N/A' and isinstance(actual_prog, (float, int)):
            planned_prog = f"{actual_prog + (predicted_delay * 0.5):.2f}"
            actual_prog = f"{actual_prog:.2f}"
            
        report = []
        report.append(f"Floor {floor_no} - Day {day_number}")
        report.append("-" * 35)
        report.append(f"Planned Progress: {planned_prog}%")
        report.append(f"Actual Progress: {actual_prog}%")
        report.append(f"Estimated Delay: {predicted_delay:.2f} days")
        report.append(f"Delay Risk: {predicted_risk}")
        report.append("")
        report.append("Suggested Actions:")
        for rec in recommendations:
            report.append(f"• {rec}")
        report.append(f"Confidence: {confidence}")
        
        return "\n".join(report)

    def generate_dict_report(self, input_data, original_row=None):
        
        scaled_input = self.processor.transform_input(input_data)
        predicted_delay = float(self.delay_model.predict(scaled_input)[0])
        predicted_risk = self.risk_classifier.predict_risk(scaled_input)[0]
        recommendation_payload = self.recommender.generate_recommendations(input_data, predicted_delay)
        confidence = self.conf_estimator.estimate(predicted_delay)
        
        floor_no = original_row.get('floor_no', 'N/A') if original_row else 'N/A'
        day_number = input_data.get('day_number', 'N/A')
        actual_prog = original_row.get('actual_progress', 'N/A') if original_row else 'N/A'
        
        planned_prog_str = "N/A"
        actual_prog_str = "N/A"
        if actual_prog != 'N/A' and isinstance(actual_prog, (float, int)):
            planned_prog_str = f"{actual_prog + (predicted_delay * 0.5):.0f}%"
            actual_prog_str = f"{actual_prog:.0f}%"

        # The RecommendationEngine payload is a list.
        # We need to extract the mathematical suggestion vs operational advice.
        suggested_actions = []
        operational_advice = []
        
        flag = "suggested"
        for line in recommendation_payload:
            if "Operational Advice:" in line:
                flag = "operational"
                continue
            line = line.strip().replace("• ", "")
            if flag == "suggested" and line:
                suggested_actions.append(line)
            elif flag == "operational" and line:
                operational_advice.append(line)

        return {
            "floor": f"Floor {floor_no} – Day {day_number}",
            "planned_progress": planned_prog_str,
            "actual_progress": actual_prog_str,
            "estimated_delay": f"{predicted_delay:.1f} days",
            "delay_risk": predicted_risk,
            "suggested_actions": suggested_actions,
            "operational_advice": operational_advice,
            "confidence": confidence
        }
