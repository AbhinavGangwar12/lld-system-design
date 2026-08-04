from abc import ABC, abstractmethod
from typing import List

class ChartWidget(ABC):
    @abstractmethod
    def render_chart(self, data: List[dict]) -> str:
        """Renders the chart based on the provided data."""
        pass

class DataExporter(ABC):
    @abstractmethod
    def export_data(self, data: List[dict])-> str:
        """Exports the data in a specific format."""
        pass

class EnterpriseChartWidget(ChartWidget):
    def render_chart(self, data: List[dict]) -> str:
        print(f"[Enterprise] Rendering heavy interactive D3.js chart for {len(data)} rows.")
        return "<html><script>/* Heavy interactive chart logic */</script></html>"

class EnterpriseDataExporter(DataExporter):
    def export_data(self, data: List[dict]) -> bytes:
        print(f"[Enterprise] Exporting rich Excel (.xlsx) file with styling.")
        return b"PK\x03\x04... (Excel binary data)"

class MobileChartWidget(ChartWidget):
    def render_chart(self, data: List[dict]) -> str:
        print(f"[Mobile] Rendering lightweight chart for {len(data)} rows.")
        return "<html><script>/* Lightweight chart logic */</script></html>"

class MobileDataExporter(DataExporter):
    def export_data(self, data: List[dict]) -> str:
        print(f"[Mobile] Exporting simple CSV file.")
        return "id,name,value\n1,Item1,100\n2,Item2,200\n"

class DashboardWidgetFactory(ABC):
    @abstractmethod
    def create_chart_widget(self) -> ChartWidget:
        """Creates a chart widget."""
        pass

    @abstractmethod
    def create_data_exporter(self) -> DataExporter:
        """Creates a data exporter."""
        pass

class EnterpriseDashboardWidgetFactory(DashboardWidgetFactory):
    def create_chart_widget(self) -> ChartWidget:
        return EnterpriseChartWidget()

    def create_data_exporter(self) -> DataExporter:
        return EnterpriseDataExporter()
class MobileDashboardWidgetFactory(DashboardWidgetFactory):
    def create_chart_widget(self) -> ChartWidget:
        return MobileChartWidget()

    def create_data_exporter(self) -> DataExporter:
        return MobileDataExporter()

class DashboardGenerator:
    def __init__(self, factory: DashboardWidgetFactory):
        self.factory = factory

    def generate_dashboard(self, data: List[dict]) -> None:
        print("Generating dashboard...")
        chart = self.factory.create_chart_widget()
        exporter = self.factory.create_data_exporter()

        rendered_html = chart.render_chart(data)
        exported_data = exporter.export_data(data)

        print("Dashboard generated successfully.")

if __name__ == "__main__":
    # Sample data
    sample_data = [
        {"id": 1, "name": "Item1", "value": 100},
        {"id": 2, "name": "Item2", "value": 200},
    ]

    # Generate Enterprise Dashboard
    print("=== Enterprise Dashboard ===")
    enterprise_factory = EnterpriseDashboardWidgetFactory()
    enterprise_dashboard = DashboardGenerator(enterprise_factory)
    enterprise_dashboard.generate_dashboard(sample_data)

    print("\n=== Mobile Dashboard ===")
    mobile_factory = MobileDashboardWidgetFactory()
    mobile_dashboard = DashboardGenerator(mobile_factory)
    mobile_dashboard.generate_dashboard(sample_data)
        