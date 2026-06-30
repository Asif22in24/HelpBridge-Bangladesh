"""
Matching Skill for HelpBridge Bangladesh.
Provides core utility functions to calculate match scores between help requests and volunteers.
"""

def is_blood_compatible(donor: str, recipient: str) -> bool:
    """
    Checks if a donor's blood group is compatible with a recipient's blood group.
    
    Standard Blood Compatibility Matrix:
    - O- is the universal donor.
    - AB+ is the universal recipient.
    """
    if not donor or not recipient:
        return True # Default to true if not specified
        
    donor = donor.strip().upper()
    recipient = recipient.strip().upper()
    
    # Blood compatibility mapping (Donor -> Recipients they can give to)
    compatibility = {
        "O-": ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"],
        "O+": ["O+", "A+", "B+", "AB+"],
        "A-": ["A-", "A+", "AB-", "AB+"],
        "A+": ["A+", "AB+"],
        "B-": ["B-", "B+", "AB-", "AB+"],
        "B+": ["B+", "AB+"],
        "AB-": ["AB-", "AB+"],
        "AB+": ["AB+"]
    }
    
    allowed_recipients = compatibility.get(donor, [])
    return recipient in allowed_recipients

def calculate_match_score(request: dict, volunteer: dict) -> dict:
    """
    Calculates a match score from 0 to 100 between a request and a volunteer.
    
    Args:
        request (dict): The parsed help request (keys: category, district, area, blood_group).
        volunteer (dict): A volunteer profile from the database.
        
    Returns:
        dict: A dictionary containing:
            - 'is_match' (bool): True if match score > 0
            - 'score' (int): Match score out of 100
            - 'reasons' (list of str): Breakdown of the score
    """
    score = 0
    reasons = []
    
    # 1. Availability check (Essential prerequisite)
    if volunteer.get("availability") != "Available":
        return {"is_match": False, "score": 0, "reasons": ["Volunteer is currently busy or unavailable."]}
        
    # 2. Category Match (Max 40 points)
    req_category = request.get("category", "").strip().lower()
    vol_categories = [c.strip().lower() for c in volunteer.get("categories", [])]
    
    category_matched = False
    for vc in vol_categories:
        if req_category in vc or vc in req_category:
            category_matched = True
            break
            
    if category_matched:
        score += 40
        reasons.append("Category match (+40 pts)")
    else:
        # Category mismatch means no match at all
        return {"is_match": False, "score": 0, "reasons": [f"Category mismatch: volunteer does not support '{request.get('category')}'."]}
        
    # 3. Blood Group Compatibility (Max 20 points, only applicable for 'Blood' category)
    if req_category == "blood":
        req_blood = request.get("blood_group")
        vol_blood = volunteer.get("blood_group")
        
        if req_blood and vol_blood:
            if is_blood_compatible(vol_blood, req_blood):
                score += 20
                reasons.append(f"Compatible blood donor: {vol_blood} to {req_blood} (+20 pts)")
            else:
                return {
                    "is_match": False,
                    "score": 0, 
                    "reasons": [f"Incompatible blood donor: Donor is {vol_blood}, but Recipient needs {req_blood}."]
                }
        else:
            # Blood group unspecified, default pass
            score += 10
            reasons.append("Blood group match details unspecified (+10 pts)")
            
    # 4. Location Proximity (Max 40 points)
    req_district = request.get("district", "").strip().lower()
    vol_district = volunteer.get("district", "").strip().lower()
    
    req_area = request.get("area", "").strip().lower()
    vol_area = volunteer.get("area", "").strip().lower()
    
    if req_district == vol_district:
        if req_area == vol_area:
            score += 40
            reasons.append(f"Exact location match: Same area ({volunteer.get('area')}, {volunteer.get('district')}) (+40 pts)")
        else:
            score += 20
            reasons.append(f"District match, different area: Same district ({volunteer.get('district')}) but volunteer in {volunteer.get('area')} vs requester in {request.get('area')} (+20 pts)")
    else:
        # Location is outside district
        reasons.append(f"Different district: volunteer in {volunteer.get('district')} vs requester in {request.get('district')} (+0 pts)")
        
    return {
        "is_match": score > 0,
        "score": score,
        "reasons": reasons
    }

def find_matches(request: dict, volunteers: list) -> list:
    """
    Matches a request against a list of volunteers and returns ranked results.
    
    Args:
        request (dict): The help request dictionary.
        volunteers (list): List of volunteer dicts.
        
    Returns:
        list: Sorted list of match details (each containing 'volunteer' and match details).
    """
    matches = []
    for vol in volunteers:
        match_result = calculate_match_score(request, vol)
        if match_result["is_match"]:
            matches.append({
                "volunteer": vol,
                "score": match_result["score"],
                "reasons": match_result["reasons"]
            })
            
    # Sort matches by score descending
    matches.sort(key=lambda x: x["score"], reverse=True)
    return matches
