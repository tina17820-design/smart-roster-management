from app import models as m, schemas as sc
from app.routes.crud import crud

routers = [
    crud("employees", m.Employee, sc.EmployeeIn, soft_delete=True),
    crud("pods", m.Pod, sc.PodIn),
    crud("leaves", m.Leave, sc.LeaveIn),
    crud("availability", m.Availability, sc.AvailabilityIn),
    crud("holidays", m.Holiday, sc.HolidayIn),
]
