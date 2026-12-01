from graph.prereq_graph import getCoursePrereqs
from planGenerator.plan_validation import G, course_validation
from database.queries import get_user_data

#generates a plan using input from a student
#potential_plan 
def generate_plan(student_id, term_id, course_ids):

    #makes sure the studen exisits
    if not get_user_data(student_id):
        return {"Success": False,
                "Message": "Student not found."}

    #makes sure the course list is not empty
    if not course_ids:
        return {"Success": False,
                "Message": "At least one course is required."}

    #used to store the plan
    plan = []

    #checks if the requested class can be taken
    for course in course_ids:
        result = course_validation(G, student_id, course, term_id)
        #if a course can't be taken, replace it, unless the course id isn't valid
        if not result["eligible"]:
            #makes sure all course ids are valid
            if result["reason"] == "invalid_course":
                return {"Success": False,
                        "Message": "An invalid course ID was used"}
            #replace the invalid course with a valid one
            replacement = None
            prereqs = getCoursePrereqs(G, course)

            for potential in prereqs.nodes:

                #skip over relationship nodes
                if prereqs.nodes[potential].get("node_type") != "course":
                    continue

                potential_result = course_validation(G, student_id, potential, term_id)
                #when a course is found
                if potential_result["eligible"] and potential not in plan:
                    replacement = potential
                    break
            #in case there is no course that can be taken
            if replacement is None:
                return {"Success": False,
                        "Message": "No valid replacement found"}

            #add the course id to the list
            plan.append(replacement)

        #if a course can be taken, add it to the plan
        else:
            plan.append(course)

    #format the plan
    valid_plan = {"Success": True,
                  "student_id": student_id,
                  "term_id": term_id,
                  "plan": plan}
    
    return valid_plan