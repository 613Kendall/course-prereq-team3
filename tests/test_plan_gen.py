from planGenerator.plan_gen import generate_plan

#mock data
# should generate a plan
student1 = {"student_id": 2,
            "term_id": 3,
            "course_ids": [201429]}
#should fail due to student_id
student2 = {"student_id": 7,
            "term_id": 4,
            "course_ids": [270]}
#should fail due to invalid term
student3 = {"student_id": 1,
            "term_id": 40,
            "course_ids": [270]}
#should fail due to invalid list
student4 = {"student_id": 1,
            "term_id": 4,
            "course_ids": []}
#should fail due to invalid course_id
student5 = {"student_id": 1,
            "term_id": 4,
            "course_ids": [270, 1]}

#should make a plan
def test_plan1():
    result = generate_plan(
        student1["student_id"],
        student1["term_id"],
        student1["course_ids"]
    )

    print(result)
    assert result["Success"]



