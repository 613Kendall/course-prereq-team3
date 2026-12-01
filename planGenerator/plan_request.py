from pydantic import BaseModel

#defines a request to get relevent data for the semester
#a request from the frontend must include the data below in the same format
class SemesterPlanRequest(BaseModel):
    student_id: int
    term_id: int
    course_ids: list[int]