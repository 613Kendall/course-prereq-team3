#way to access other libraries
from typing import Optional
from fastapi import HTTPException, APIRouter, Query
from database.init_db import supabase
from database.types import Plan
from planGenerator.plan_request import SemesterPlanRequest
from planGenerator.plan_gen import generate_plan
from catalog.Classes import get_course

#way to access fast api routes
router = APIRouter()

#format for the get commands of the endpoints
def format(rows: list) -> list[dict]:

    #creates empty dictionary
    plans = {}

    #for row in rows, place plan id and studnet id in a variable
    for row in rows:

        identifier = (row["student_id"], row["plan_id"])

        #if identifier not in plan place the new plan item in plan
        if identifier not in plans:

            plans[identifier] = { "plan_id": row["plan_id"], "student_id": row["student_id"], "total_credits":0.0,  "terms":{}}

        #get term
        term_id = row["term_id"]

        #if term is not in plan place term id anc course and credits in plan
        if term_id not in plans[identifier]["terms"]:

            plans[identifier]["terms"][term_id] = { "term_id": term_id, "course_ids": [], "credits": [], "total_credits": 0.0}

        #get credits value

        credits = float(row.get("credits") or 0.0)

        #set all variable in terms to there asociated value
        plans[identifier]["terms"][term_id]["course_ids"].append(row["course_id"])
        plans[identifier]["terms"][term_id]["credits"].append(credits)
        plans[identifier]["terms"][term_id]["total_credits"] += credits
        plans[identifier]["total_credits"] += credits


    #creates an empty array
    result = []

    #for a plan in plan values get the list and place in result
    for plan in plans.values():

        plan["terms"] = list(plan["terms"].values())
        result.append(plan)
 
    #return results
    return result

#get plan for all (no inputs) or get plan for a student
@router.get("/plans", response_model=list[Plan])
def get_plans(student_id: Optional[int] = Query(None)):


    try:
        #defaults to get all values
        all_items = []
        size = 100
        start = 0

        #while true get all valuse in the student planner
        while True:

            query = (

                supabase
                .table("Student_planners")
                .select("*")
                .order("student_id")
                .order("plan_id")
                .order("item_id")
                .range(start, start + size -1)

            )

            #if student id is given, set value for lookup
            if student_id is not None:

                query = query.eq("student_id", student_id)

            #execute response
            response = query.execute()

            #sets a batch of data
            batch = response.data
            all_items.extend(batch)

            #end loop if less then size
            if len(batch) < size:

                break


            start += size

        #return info in formate defined above
        return format(all_items)

    #throw exception
    except Exception as e:

        raise HTTPException(status_code = 500, detail = str(e)) from e
            

#gets plan from plan id and student id
@router.get("/plans/{plan_id}", response_model=Plan)
def get_plan(plan_id: int, student_id: int = Query(...)):



    try:

        #response gets data from student and plan id values
        response = (

            supabase
            .table("Student_planners")
            .select("*")
            .eq("plan_id", plan_id)
            .eq("student_id", student_id)
            .order("item_id")
            .execute()

        )

        #if no data throw exception
        if not response.data:

            raise HTTPException(status_code=404, detail= f"Plan {plan_id} not found")

        #return data
        return format(response.data)[0]

    #throw exceptions
    except HTTPException:

        raise

    except Exception as e:

        raise HTTPException(status_code = 500, detail = str(e)) from e
            


#delete a whole plan based on student id and plan id
@router.delete("/plans/{plan_id}")
def delete_plan(plan_id: int, student_id: int = Query(...)):

    try:

        #finds plan and deletes it based on student id and plan id
        response = (

            supabase
            .table("Student_planners")
            .delete()
            .eq("plan_id", plan_id)
            .eq("student_id", student_id)
            .order("item_id")
            .execute()

        )


        #if no data raise exceptiom
        if not response.data:

            raise HTTPException(status_code=404, detail= f"Plan {plan_id} not found")

        #return that data was deleted
        return {"Message": f"Plan {plan_id} for student {student_id} deleted successfully"}

    #throw exception
    except HTTPException:

        raise

    except Exception as e:

        raise HTTPException(status_code = 500, detail = str(e)) from e


#endpoint to generate a semester plan
@router.post("/plans")
def create_plan(requset: SemesterPlanRequest):
    plan = generate_plan(requset.student_id, requset.term_id, requset.course_ids)

    #insert a plan into the database if a plan was made
    if plan["Success"]:

        #find the plan id for the user
        response = (
            supabase.table("Student_planners")
            .select("plan_id")
            .eq("student_id", plan["student_id"])
            .order("plan_id", desc=True)
            .limit(1)
            .execute()
        )

        #set the current plan_id
        if response.data:
            next_plan_id = response.data[0]["plan_id"] + 1
        else:
            next_plan_id = 1

        for course in plan["plan"]:
            supabase.table("Student_planners").insert({
                "student_id": plan["student_id"],
                "plan_id": next_plan_id,
                "course_id": course,
                "term_id": plan["term_id"],
                "credits": get_course(course).credits
            }).execute()

    return plan


#endpoint to update a semester plan
@router.put("/plans/{plan_id}")
def update_plan(plan_id: int, requset: SemesterPlanRequest):
    plan = generate_plan(requset.student_id, requset.term_id, requset.course_ids)

    #insert a plan into the database if a plan was made raise error if not
    if not plan.get("Success"):

        raise HTTPException(status_code= 400, detail = plan.get("message","unable update plan"))

    try:
        #find the plan id for the user
        response = (
            supabase.table("Student_planners")
            .select("plan_id")
            .eq("student_id", plan["student_id"])
            .eq("plan_id", plan_id)
            .limit(1)
            .execute()
        )
        #if no data, raise error
        if not response.data:
            raise HTTPException(status_code = 404, detail = f"Plan {plan_id} not found for student {requset.student_id}")

        #delete original plan
        (
            supabase
            .table("Student_planners")
            .delete()
            .eq("plan_id", plan_id)
            .eq("student_id", requset.student_id)
            .execute()

        )

        #replace plan with the new one
        update_row = []
        for course_id in plan["plan"]:
            course_info = get_course(course_id)

            if course_info:

                credits = course_info.credits

            else:

                credits = 0.0

            update_row.append({
                "student_id": requset.student_id,
                "plan_id": plan_id,
                "course_id": course_id,
                "term_id": plan["term_id"],
                "credits": credits
            })

        #update table
        if update_row:
            supabase.table("Student_planners").insert(update_row).execute()

        plan["plan_id"] = plan_id

        #return the plan
        return plan

    #incase of errors
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update plan: {str(e)}") from e












