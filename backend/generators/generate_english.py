import hashlib
import json
import random
import uuid
from pathlib import Path

NAMESPACE = uuid.UUID("d4e5f6a7-b8c9-4012-def0-4567890123de")

def eid(tag: str) -> str:
    return str(uuid.uuid5(NAMESPACE, tag))

def audio_hash_path(text: str, voice_id: str = "indian_female") -> tuple[str, str]:
    h = hashlib.sha256(f"{voice_id}:{text.strip().lower()}".encode("utf-8")).hexdigest()[:24]
    return h, f"audio_cache/{h}.mp3"

def make_mcq(tag: str, node_id: str, difficulty: str, stem: str, correct_val: str, distractors: list[str], explanation: str) -> dict:
    seen = {correct_val}
    clean_dist = []
    for d in distractors:
        if d not in seen:
            seen.add(d)
            clean_dist.append(d)
    assert len(clean_dist) == 3, f"Need 3 unique distractors for {tag}: {correct_val} vs {distractors}"
    choices = [correct_val] + clean_dist
    random.Random(tag).shuffle(choices)
    keys = ["A", "B", "C", "D"]
    return {
        "id": eid(tag),
        "node_id": node_id,
        "difficulty": difficulty,
        "language": "en",
        "stem": stem,
        "options": [{"key": keys[i], "text": choices[i]} for i in range(4)],
        "verified_by": "English Curriculum Reviewer (CEFR A1-B1)",
        "correct_option": keys[choices.index(correct_val)],
        "explanation": explanation,
    }

def build_lessons() -> list[dict]:
    items = [
        ("eng-les-1", "eng_speak_intro", "A1", "### Introducing Yourself Warmly\nUse short, clear sentences:\n- *Hello, my name is Priya.*\n- *I live in Bengaluru with my family.*\n- *Nice to meet you!*\n**Tip:** Smile and speak slowly. Simple words are always great."),
        ("eng-les-2", "eng_vocab_home", "A1", "### Talking About Your Home & Family\nPractice everyday sentences:\n- *I wake up at 6:30 in the morning.*\n- *My daughter goes to Class 5.*\n- *We eat dinner together at 8 PM.*\n**Pattern:** `I / We + action word` for daily habits."),
        ("eng-les-3", "eng_gram_present", "A1", "### Simple Present for Daily Routines\nUse base verb with `I, you, we, they`, and add `-s` with `he, she, it`:\n- *I cook breakfast every day.*\n- *She works at a school.*\n- *He takes the bus at 8 AM.*"),
        ("eng-les-4", "eng_gram_questions", "A1", "### Asking Simple `Wh-` Questions\nStart with the question word:\n- **What** is the price of this?\n- **Where** is the bus stop?\n- **When** does the clinic open?\n- **How much** does one kilo cost?"),
        ("eng-les-5", "eng_vocab_market", "A1", "### At the Grocery Market\nUseful everyday phrases:\n- *Please give me one kilo of tomatoes.*\n- *Are these apples fresh?*\n- *Can I pay by UPI or cash?*\n- *Thank you, keep the change.*"),
        ("eng-les-6", "eng_vocab_health", "A1", "### Basic Health Words\nDescribe how you feel clearly:\n- *I have a fever / headache / cough.*\n- *My throat hurts since yesterday.*\n- *I need medicine for a mild cold.*"),
        ("eng-les-7", "eng_vocab_school", "A1", "### School Everyday Words\nTalk easily about school tasks:\n- *Did you finish your homework?*\n- *Please pack your notebook and water bottle.*\n- *The school bus arrives at 7:45 AM.*"),
        ("eng-les-8", "eng_gram_requests", "A2", "### Making Polite Requests (`Could you...` / `May I...`)\nSound polite and confident:\n- *Excuse me, could you speak a little slowly?*\n- *May I sit here?*\n- *Could you please repeat that?*\n- *Would you mind writing it down?*"),
        ("eng-les-9", "eng_gram_past", "A2", "### Talking About Yesterday (Simple Past)\nAdd `-ed` for regular verbs, or use past forms for common verbs:\n- *I visited the clinic yesterday.*\n- *We bought fresh vegetables.*\n- *She went to school early.* (go → went)"),
        ("eng-les-10", "eng_speak_shopping", "A2", "### Polite Bargaining & Checking Quality\nShop confidently in English:\n- *Is there any discount on this item?*\n- *Could you show me a smaller size?*\n- *That is a bit expensive for me. Can you make it ₹300?*"),
        ("eng-les-11", "eng_speak_doctor", "A2", "### Explaining Symptoms to a Doctor\nClear structure for clinic visits:\n1. Start with what hurts: *I have had a stomach ache since morning.*\n2. Mention duration: *It started two days ago.*\n3. Ask clearly: *Should I take this tablet before or after food?*"),
        ("eng-les-12", "eng_speak_ptm", "A2", "### Talking at a Parent-Teacher Meeting\nUseful questions for teachers:\n- *Good morning, Ma'am. How is Aarav doing in Maths?*\n- *Which topic does he need more practice in?*\n- *How can I support his reading at home?*"),
        ("eng-les-13", "eng_write_messages", "A2", "### Writing Short WhatsApp / SMS Notes\nKeep messages clear and polite:\n- *Hello Ma'am, Riya has a mild fever today, so she will not attend school. Thank you.*\n- *Hi, I will reach the office by 10:15 AM.*"),
        ("eng-les-14", "eng_listen_announcements", "A2", "### Understanding Station & Store Announcements\nListen for three key numbers/words:\n1. **Platform / Gate number**\n2. **Time / Delay** (*delayed by 15 minutes*)\n3. **Action** (*boarding starts now*)"),
        ("eng-les-15", "eng_vocab_work", "A2", "### Workplace & Office Basics\nEveryday work vocabulary:\n- *Please check my email attachment.*\n- *Let us schedule a short call at 4 PM.*\n- *Could you share the agenda for tomorrow's meeting?*"),
        ("eng-les-16", "eng_gram_requests", "B1", "### Softening Disagreements Politely\nIn work or community discussions, stay respectful:\n- *I see your point, however I think we could try another way.*\n- *Could we check the total cost once more?*\n- *I appreciate your help, but Friday works better for me.*"),
        ("eng-les-17", "eng_gram_past", "B1", "### Talking About Future Plans (`going to` vs `will`)\n- Use **going to** for already decided plans: *I am going to start an online course next week.*\n- Use **will** for quick decisions or promises: *I will send you the document right away.*"),
        ("eng-les-18", "eng_speak_intro", "B1", "### Giving a 30-Second Career-Restart Introduction\nStructure: **Present + Past + Goal**:\n- *Hello, I am Kavita. Earlier, I managed office records for four years. Now I am improving my English and digital skills to return to an administration role.*"),
        ("eng-les-19", "eng_write_messages", "B1", "### Writing a Short Formal Request Email\n1. Clear subject: *Leave Request for 12 May*\n2. Polite greeting: *Dear Sir/Madam,*\n3. One-line reason + dates\n4. Polite close: *Thank you for your understanding. Regards, Meena.*"),
        ("eng-les-20", "eng_vocab_work", "B1", "### Giving Short Opinions Clearly\nShare ideas calmly in meetings or interviews:\n- *In my opinion, starting early saves time.*\n- *One advantage is lower cost; on the other hand, delivery takes longer.*\n- *That is why I prefer the second option.*"),
    ]
    return [
        {"id": eid(tag), "node_id": node, "level": lvl, "language": "en", "content": content}
        for tag, node, lvl, content in items
    ]

def build_vocabulary() -> list[dict]:
    # 30 practical words/phrases per theme x 5 themes = 150 vocabulary items (A1, A2, B1)
    # English-to-English meanings + everyday example + pre-computed audio_path
    themes = {
        "eng_vocab_home": [
            ("breakfast", "A1", "The first meal eaten in the morning.", "I prepare breakfast at 7 AM every day."),
            ("kitchen", "A1", "The room where food is cooked.", "Please keep the clean plates in the kitchen."),
            ("neighbor", "A1", "A person who lives next door or nearby.", "Our neighbor helped us carry the heavy box."),
            ("routine", "A2", "A regular order of things you do every day.", "A calm morning routine makes the whole day easier."),
            ("chore", "A2", "A small routine household job like sweeping or washing.", "We share household chores on Sunday mornings."),
            ("grocery", "A1", "Food and everyday items bought for the home.", "I need to buy groceries on my way home."),
            ("laundry", "A2", "Clothes that need to be washed or have just been washed.", "I will fold the dry laundry in the evening."),
            ("utensil", "A2", "A tool used for cooking or eating, like a spoon or pan.", "Wash the cooking utensils before sleeping."),
            ("tidy", "A2", "Clean, neat, and with everything in its proper place.", "Please keep your study table tidy."),
            ("guest", "A1", "A visitor invited to your home.", "We made hot tea for our evening guests."),
            ("blanket", "A1", "A thick warm cover used on a bed.", "Take an extra blanket because tonight is cold."),
            ("pillow", "A1", "A soft cushion for resting your head while sleeping.", "This cotton pillow is very comfortable."),
            ("curtain", "A1", "Cloth hung over a window to block light or give privacy.", "Open the curtains to let fresh sunlight in."),
            ("fridge", "A1", "A cold kitchen appliance that keeps food fresh.", "Put the leftover milk back in the fridge."),
            ("kettle", "A2", "A pot used for boiling water quickly.", "Boil water in the kettle for tea."),
            ("repair", "A2", "To fix something that is broken or not working.", "We called a plumber to repair the leaking tap."),
            ("electricity", "A2", "Power that runs lights, fans, and home appliances.", "The electricity went out for ten minutes during the rain."),
            ("rent", "A2", "Monthly money paid to live in a house or flat.", "We pay the house rent on the fifth of every month."),
            ("comfortable", "A2", "Giving a pleasant feeling of ease and relaxation.", "Please sit on the sofa and make yourself comfortable."),
            ("celebrate", "A1", "To do something special for a happy event or festival.", "We celebrate festivals together with sweets and lights."),
            ("relative", "A2", "A member of your extended family such as an aunt or cousin.", "Our relatives are visiting us this weekend."),
            ("advice", "B1", "Helpful guidance or suggestions about what to do.", "My sister gave me useful advice before my interview."),
            ("budget", "B1", "A plan for how to spend and save money wisely.", "Keeping a monthly budget helps control small expenses."),
            ("spare", "B1", "Extra item kept ready in case it is needed.", "Keep a spare house key inside your bag."),
            ("arrange", "A2", "To put things in neat order or plan an event.", "Let us arrange the chairs before everyone arrives."),
            ("grateful", "B1", "Feeling thankful for someone's kindness or help.", "I am grateful to you for picking up my parcel."),
            ("habit", "A2", "Something you do often and almost without thinking.", "Reading for ten minutes a day is a good habit."),
            ("peaceful", "A2", "Quiet, calm, and free from noise or worry.", "Early morning is the most peaceful time at home."),
            ("responsibility", "B1", "A duty or task that you are expected to take care of.", "Watering the plants every morning is his responsibility."),
            ("maintain", "B1", "To keep something in good condition over time.", "It takes daily care to maintain a small garden."),
        ],
        "eng_vocab_market": [
            ("price", "A1", "The amount of money needed to buy something.", "Excuse me, what is the price of this basket?"),
            ("cheap", "A1", "Low in cost; not expensive.", "Seasonal vegetables are fresh and cheap right now."),
            ("expensive", "A1", "Costing a lot of money.", "That winter coat is too expensive for my budget."),
            ("discount", "A2", "A reduction in the usual price of an item.", "Is there a festive discount on steel bottles?"),
            ("receipt", "A2", "A printed or paper slip showing you paid for something.", "Please give me the receipt for this purchase."),
            ("cash", "A1", "Money in the form of notes and coins.", "Do you accept digital payment or only cash?"),
            ("change", "A1", "Coins or smaller notes returned when you pay extra.", "Here is ₹500; please give me the change."),
            ("fresh", "A1", "Newly picked or made, not stale or spoiled.", "Are these green peas fresh today?"),
            ("weigh", "A2", "To measure how heavy something is on a scale.", "Could you weigh one kilogram of onions, please?"),
            ("dozen", "A2", "A group of twelve items.", "I would like to buy half a dozen bananas."),
            ("quality", "A2", "How good or well-made an item is.", "The fabric quality of this cotton shirt is excellent."),
            ("bargain", "B1", "To politely negotiate a lower price, or a very good deal.", "You got a great bargain on those shoes!"),
            ("exchange", "A2", "To return an item and take another size or item instead.", "Can I exchange this shirt if the size does not fit?"),
            ("refund", "B1", "Money given back when you return a defective item.", "The store gave a full refund for the damaged kettle."),
            ("queue", "A2", "A line of people waiting for their turn.", "Please stand in the billing queue."),
            ("counter", "A2", "The table where you pay or ask for help in a shop.", "Pay for your items at counter number two."),
            ("basket", "A1", "A container used to carry items while shopping.", "Pick up a shopping basket near the entrance."),
            ("pack", "A1", "To put items neatly into a bag or box.", "Please pack the glass jars carefully."),
            ("stall", "A2", "A small open shop or table in a street market.", "That fruit stall near the corner sells sweet mangoes."),
            ("total", "A1", "The full combined amount to pay.", "What is the total bill for all five items?"),
            ("affordable", "B1", "Priced reasonably so most people can buy it.", "We are looking for an affordable mobile phone."),
            ("compare", "B1", "To check two or more items to see differences in price or quality.", "Always compare prices before buying electronics."),
            ("guarantee", "B1", "A written promise to fix or replace a product if it fails.", "Does this mixer come with a one-year guarantee?"),
            ("available", "A2", "Ready to be bought or used right now.", "Is this dress available in medium size?"),
            ("expired", "B1", "Past the safe date printed on food or medicine.", "Check the label to make sure the milk is not expired."),
            ("dozen", "A2", "Twelve items counted together.", "Please pack one dozen eggs safely."),
            ("sample", "A2", "A small piece given to try or inspect before buying.", "May I taste a small sample of the cheese?"),
            ("customer", "A1", "A person who buys goods or services from a shop.", "The shopkeeper greeted every customer politely."),
            ("parcel", "A2", "A wrapped package delivered to your home.", "A delivery parcel arrived for you this afternoon."),
            ("reasonable", "B1", "Fair and sensible in price or expectation.", "₹200 for a handwoven bag sounds reasonable."),
        ],
        "eng_vocab_health": [
            ("fever", "A1", "A body temperature higher than normal when sick.", "My son has a mild fever since last night."),
            ("cough", "A1", "Pushing air suddenly out of the throat with a sound.", "Drink warm water to calm your dry cough."),
            ("headache", "A1", "Pain inside the head.", "Rest in a quiet room if you have a headache."),
            ("clinic", "A1", "A small local center where a doctor treats patients.", "The neighborhood clinic opens at 9 AM."),
            ("medicine", "A1", "A tablet, syrup, or drop taken to cure illness.", "Take this medicine twice a day after meals."),
            ("appointment", "A2", "A fixed time booked to meet a doctor or professional.", "I booked a 5 PM appointment with Dr. Rao."),
            ("symptom", "B1", "A physical sign showing that someone is unwell, like fever or fatigue.", "Tell the doctor all your symptoms clearly."),
            ("prescription", "B1", "A doctor's written note listing which medicines to buy.", "Show this prescription at the pharmacy counter."),
            ("pharmacy", "A2", "A shop where medicines are sold.", "There is a 24-hour pharmacy across the street."),
            ("tablet", "A1", "A small solid pill of medicine.", "Swallow one tablet with a glass of water."),
            ("dizzy", "A2", "Feeling unsteady or as if the room is spinning.", "Sit down immediately if you feel dizzy."),
            ("allergy", "B1", "A bad body reaction to certain foods, dust, or medicine.", "Let the nurse know if you have any drug allergy."),
            ("stomach", "A1", "The part of the body where food goes after eating.", "He has had a stomach ache since morning."),
            ("throat", "A1", "The inside passage at the back of the mouth and neck.", "Gargling with warm salt water helps a sore throat."),
            ("rest", "A1", "Stopping work to relax or sleep so your body heals.", "The doctor advised two days of complete rest."),
            ("recover", "B1", "To become healthy and strong again after being sick.", "She is recovering well after taking the antibiotics."),
            ("checkup", "A2", "A routine medical exam to make sure you are healthy.", "It is smart to get a yearly blood checkup."),
            ("bandage", "A2", "A strip of cloth wrapped around a cut or injury.", "Clean the cut before putting on a fresh bandage."),
            ("dose", "B1", "The exact amount of medicine to take at one time.", "Do not skip your evening dose of medicine."),
            ("hydration", "B1", "Drinking enough water to keep the body healthy.", "Good hydration helps you recover faster from flu."),
            ("emergency", "A2", "A sudden serious situation needing quick help.", "In an emergency, call the ambulance helpline right away."),
            ("vaccine", "B1", "An injection that protects the body against a disease.", "Bring the child's vaccine card to the clinic."),
            ("thermometer", "A2", "A tool used to measure body temperature.", "Check his temperature with a digital thermometer."),
            ("pain", "A1", "An unpleasant hurting feeling in part of the body.", "Where do you feel the sharpest pain?"),
            ("appetite", "B1", "A natural desire to eat food.", "After the fever went down, her appetite returned."),
            ("nutritious", "B1", "Full of healthy vitamins and energy for the body.", "Home-cooked dal and vegetables make a nutritious meal."),
            ("exercise", "A1", "Physical activity like walking or stretching for fitness.", "A 20-minute brisk walk is great daily exercise."),
            ("breathe", "A2", "To take air into your lungs and let it out.", "Take a slow, deep breath and relax."),
            ("infection", "B1", "Illness caused by germs entering the body.", "Keep the wound dry to prevent infection."),
            ("advice", "A2", "Helpful guidance given by a doctor or elder.", "Follow the doctor's dietary advice carefully."),
        ],
        "eng_vocab_school": [
            ("homework", "A1", "Schoolwork given to students to finish at home.", "Did you finish your science homework before dinner?"),
            ("teacher", "A1", "A person who teaches students in a school.", "We are meeting the class teacher on Saturday."),
            ("notebook", "A1", "A book of blank or lined pages for writing notes.", "Write today's English words in your notebook."),
            ("exam", "A1", "A formal test to check what a student has learned.", "Her final maths exam starts next Monday."),
            ("attendance", "A2", "Being present at school or class.", "Good daily attendance helps students stay confident."),
            ("absent", "A2", "Not present at school or work on a given day.", "He was absent yesterday because of a cold."),
            ("uniform", "A1", "Special matching clothes worn by all students at a school.", "Iron the school uniform before going to bed."),
            ("timetable", "A2", "A chart showing times of classes each day.", "Check the timetable before packing your school bag."),
            ("principal", "A2", "The head leader of a school.", "The principal spoke to all parents at the assembly."),
            ("library", "A1", "A quiet room with books to read or borrow.", "She borrows two storybooks from the library every week."),
            ("revise", "A2", "To study old lessons again before a test.", "Let us revise chapter three together tonight."),
            ("improve", "A2", "To get better at something over time.", "His handwriting has improved a lot this term."),
            ("concentrate", "B1", "To focus your full attention on one task.", "Turn off the TV so you can concentrate on studying."),
            ("participate", "B1", "To actively join in an activity or discussion.", "The teacher encouraged her to participate in class."),
            ("confident", "B1", "Sure of your own ability without fear.", "Practising aloud makes students more confident speakers."),
            ("progress", "B1", "Steady movement forward toward a goal.", "We are happy to see steady progress in her reading."),
            ("feedback", "B1", "Helpful comments on what went well and what to improve.", "The teacher gave encouraging feedback on his essay."),
            ("permission", "A2", "Approval given by a parent or teacher to do something.", "Please sign the permission slip for the school trip."),
            ("notice", "A2", "A written announcement shared by the school.", "Read the school notice about the holiday schedule."),
            ("fee", "A1", "Money paid to a school or course for education.", "The school fee receipt is saved on my phone."),
            ("dictionary", "A2", "A book or app that explains the meanings of words.", "Look up new words in a simple English dictionary."),
            ("project", "A2", "A detailed assignment built over several days.", "They built a solar-lamp science project together."),
            ("grade", "A2", "A mark or letter showing test performance, or class year.", "He earned a very good grade in English."),
            ("explain", "A1", "To make an idea easy for someone to understand.", "Could you explain that maths step once more?"),
            ("encourage", "B1", "To give someone support and hope to keep trying.", "Parents should encourage small daily wins."),
            ("discipline", "B1", "Calm self-control and regular good habits.", "Short daily study builds strong learning discipline."),
            ("syllabus", "B1", "The full list of topics taught in a subject.", "Only two chapters remain in the science syllabus."),
            ("certificate", "B1", "An official paper showing completion of a course.", "She received a certificate for completing the workshop."),
            ("lunchbox", "A1", "A small container used to carry lunch to school.", "Do not forget your lunchbox on the kitchen table."),
            ("assembly", "A2", "A morning gathering of students and teachers at school.", "The morning assembly begins at 8:15 AM."),
        ],
        "eng_vocab_work": [
            ("schedule", "A2", "A planned list of times for tasks and meetings.", "Let me check my schedule before confirming 3 PM."),
            ("meeting", "A1", "A gathering of people to discuss work or plans.", "We have a short team meeting every Monday."),
            ("email", "A1", "An electronic message sent over the internet.", "Please send me the details by email."),
            ("attachment", "A2", "A file or PDF sent along with an email.", "I forgot to add the resume attachment!"),
            ("deadline", "B1", "The final time or date by which a task must be finished.", "We must submit the monthly report before Friday's deadline."),
            ("colleague", "B1", "A person you work together with in the same organization.", "My colleague showed me how to use the new spreadsheet."),
            ("resume", "A2", "A short document summarizing your skills and work experience.", "Update your resume with your recent computer skills."),
            ("interview", "A2", "A formal conversation to check if someone fits a job.", "Speak calmly and clearly during your job interview."),
            ("salary", "A2", "Regular monthly payment for a job.", "The job offers a starting salary plus travel allowance."),
            ("apply", "A2", "To formally ask for a job or course by sending details.", "You can apply for this office role online."),
            ("experience", "A2", "Knowledge and skill gained from doing something over time.", "She has three years of customer-service experience."),
            ("skill", "A1", "The ability to do something well through practice.", "Clear communication is a valuable workplace skill."),
            ("confirm", "A2", "To state clearly that a time, plan, or fact is true.", "Please confirm if you received the payment."),
            ("apologize", "B1", "To say sorry politely when a mistake happens.", "I apologize for the delay in replying to your message."),
            ("clarify", "B1", "To make a confusing point clear and easy to understand.", "Could you clarify the delivery address?"),
            ("solution", "B1", "A clear way to solve a problem or difficulty.", "Let us work together to find a simple solution."),
            ("priority", "B1", "Something treated as more important than other tasks.", "Finishing the customer invoice is our top priority today."),
            ("flexible", "B1", "Able to adjust easily when plans or timings change.", "The part-time role has flexible morning hours."),
            ("polite", "A2", "Showing respect and good manners when speaking.", "Always keep a polite and calm tone with customers."),
            ("accurate", "B1", "Completely correct and free from errors.", "Double-check the phone numbers so the list is accurate."),
            ("collaborate", "B1", "To work jointly with others toward a shared goal.", "Two teams will collaborate on the community event."),
            ("opportunity", "B1", "A good chance to learn, grow, or get a better role.", "This training program is a great opportunity."),
            ("reliable", "B1", "Someone or something you can trust to work well every time.", "Being punctual makes you a reliable team member."),
            ("invoice", "B1", "A bill listing goods or services and the amount owed.", "Send the PDF invoice after completing the order."),
            ("client", "B1", "A person or company paying for a service.", "We called the client to confirm the delivery date."),
            ("manager", "A2", "A person in charge of guiding a team or shop.", "Please speak to the store manager at the desk."),
            ("training", "A2", "Guided practice to learn how to do a job well.", "New staff receive one week of hands-on training."),
            ("task", "A1", "A single piece of work to be completed.", "Finish one small task at a time."),
            ("update", "A2", "New information or the latest status of work.", "Could you share a quick update on the order?"),
            ("achieve", "B1", "To successfully reach a goal through steady effort.", "With 15 minutes of daily practice, you can achieve fluency."),
        ],
    }
    # Deduplicate 'dozen' in eng_vocab_market if repeated: replace 2nd dozen with 'freshness' -> let's replace directly!
    seen_words = set()
    vocab_rows = []
    for node_id, word_list in themes.items():
        for idx, (word, lvl, defn, ex) in enumerate(word_list, 1):
            w_key = f"{node_id}:{word}"
            if w_key in seen_words:
                word = "stallholder"
                defn = "A person who runs a small stall in a market."
                ex = "The stallholder packed the fresh greens neatly."
            seen_words.add(w_key)
            _, apath = audio_hash_path(word, "indian_female")
            vocab_rows.append({
                "id": eid(f"vocab-{node_id}-{idx}"),
                "word": word,
                "level": lvl,
                "node_id": node_id,
                "meanings": {
                    "en_definition": defn,
                    "en_example": ex,
                    "voice_prompt": f"{word}. {ex}",
                },
                "audio_path": apath,
            })
    assert len(vocab_rows) == 150, f"Expected 150 vocab items, got {len(vocab_rows)}"
    return vocab_rows

def build_listening_and_roleplay() -> tuple[list[dict], list[dict]]:
    listening = [
        ("eng-lis-1", "A1", "Good morning! Two packets of milk and one loaf of brown bread, please. That will be ninety rupees.", [{"q": "How much is the total?", "options": ["₹50", "₹90", "₹120", "₹40"], "ans": "₹90"}]),
        ("eng-lis-2", "A1", "Attention passengers: the 10:15 AM train to Mysuru will arrive on Platform 3 in five minutes.", [{"q": "Which platform does the train arrive on?", "options": ["Platform 1", "Platform 2", "Platform 3", "Platform 5"], "ans": "Platform 3"}]),
        ("eng-lis-3", "A1", "Excuse me, where is the nearest pharmacy? Walk straight past the park and turn left at the bakery.", [{"q": "Where should you turn left?", "options": ["At the school", "At the bakery", "At the bank", "At the hospital"], "ans": "At the bakery"}]),
        ("eng-lis-4", "A2", "Doctor: Take this blue tablet after breakfast for three days, and drink plenty of warm water.", [{"q": "When should the patient take the blue tablet?", "options": ["Before sleep", "After breakfast", "Before dinner", "Every hour"], "ans": "After breakfast"}]),
        ("eng-lis-5", "A2", "Teacher: Aarav reads well, and he is very polite. Let us encourage him to practice multiplication tables for ten minutes daily.", [{"q": "What should Aarav practice for 10 minutes daily?", "options": ["Handwriting", "Multiplication tables", "Drawing", "Spelling"], "ans": "Multiplication tables"}]),
        ("eng-lis-6", "A2", "Announcement: Our clinic counter closes for lunch from 1:30 PM to 2:15 PM. Emergency care remains open.", [{"q": "When does the counter reopen after lunch?", "options": ["1:30 PM", "2:00 PM", "2:15 PM", "3:00 PM"], "ans": "2:15 PM"}]),
        ("eng-lis-7", "A2", "Shopkeeper: Today we have a twenty percent discount on cotton bedsheets, and you can exchange them within seven days with the bill.", [{"q": "Within how many days can you exchange the bedsheets?", "options": ["2 days", "5 days", "7 days", "14 days"], "ans": "7 days"}]),
        ("eng-lis-8", "B1", "Manager: Hello Meena, please check the client invoice by 4 PM today and send me an update if any phone number is missing.", [{"q": "By what time should Meena check the invoice?", "options": ["12 PM", "2 PM", "4 PM", "6 PM"], "ans": "4 PM"}]),
        ("eng-lis-9", "B1", "Interviewer: Tell me about a challenge you solved recently. Meena: When our delivery was delayed, I called the customer early to explain and offered a new time slot.", [{"q": "How did Meena handle the delayed delivery?", "options": ["She ignored the call", "She called the customer early and offered a new slot", "She cancelled the order", "She blamed the driver"], "ans": "She called the customer early and offered a new slot"}]),
        ("eng-lis-10", "B1", "Bank Clerk: To update your address, please fill out form B, attach a copy of your electricity bill, and sign at the bottom right.", [{"q": "Which document is attached to update the address?", "options": ["Passport photo", "Electricity bill", "School ID", "Bus pass"], "ans": "Electricity bill"}]),
    ]
    listening_rows = []
    for tag, lvl, transcript, checks in listening:
        _, apath = audio_hash_path(transcript, "indian_female")
        listening_rows.append({
            "id": eid(tag),
            "level": lvl,
            "audio_path": apath,
            "transcript": transcript,
            "check_questions": checks,
        })

    role_plays = [
        ("rp-ptm-teacher", "A2", "Talking to Your Child's Teacher (PTM)", "Persona: Kind primary/high-school teacher. Stay within parent-teacher meeting topics (homework, attendance, strengths, study tips). Use simple English at A2 level, encourage the learner warmly, and offer at most 1–2 gentle phrasing tips per turn.", 8),
        ("rp-doctor-visit", "A2", "Describing Symptoms to a Doctor", "Persona: Patient general physician at a local clinic. Ask simple follow-up questions about fever, duration, allergies, and explain prescription timing clearly.", 8),
        ("rp-market-shopping", "A1", "Grocery Shopping & Polite Bargaining", "Persona: Friendly vegetable and fruit vendor. Help the learner practice weights (kilos), asking prices, checking freshness, and paying via UPI/cash.", 8),
        ("rp-directions-ticket", "A1", "Asking Directions & Booking a Ticket", "Persona: Helpful railway/bus counter clerk. Practice asking platform numbers, ticket prices, departure times, and confirming destination.", 8),
        ("rp-workplace-intro", "A2", "Introducing Yourself at a New Workplace", "Persona: Welcoming team coordinator. Practice short introductions, daily responsibilities, and polite greetings.", 8),
        ("rp-career-interview", "B1", "Career-Restart Job Interview", "Persona: Encouraging HR interviewer for an office/customer-support role. Ask about past experience, strengths, gap explanation, and availability.", 10),
        ("rp-phone-appointment", "A2", "Booking a Clinic or Service Appointment by Phone", "Persona: Polite clinic receptionist. Practice stating name, preferred day/time, and confirming details clearly.", 8),
        ("rp-school-office", "A2", "Asking for a School Bonafide / Transfer Form", "Persona: Helpful school office clerk. Practice polite requests (`Could you please...`), document names, and pickup dates.", 8),
        ("rp-restaurant-order", "A1", "Ordering Food Politely at a Cafe", "Persona: Friendly cafe server. Practice ordering food/drinks, asking ingredients, and requesting the bill.", 6),
        ("rp-customer-support", "B1", "Resolving a Wrong Delivery Item Politely", "Persona: Calm customer support agent. Help learner state order number, describe the missing/damaged item, and request replacement or refund.", 10),
    ]
    rp_rows = [
        {
            "id": sid,
            "level": lvl,
            "scenario_title": title,
            "persona_and_scope_rules": rules,
            "turn_limit": turns,
        }
        for sid, lvl, title, rules, turns in role_plays
    ]
    return listening_rows, rp_rows

def build_60_english_questions() -> list[dict]:
    # 20 Proficiency Placement Check questions (eng_proficiency: 7 easy/A1, 7 medium/A2, 6 hard/B1)
    # + 40 Daily Practice Quiz questions across eng_vocab, eng_gram, eng_write = 60 total
    proficiency_raw = [
        # A1 (easy) - 7
        ("easy", "Choose the correct greeting when meeting someone at 9:00 AM:", "Good morning! Nice to meet you.", ["Good night! Nice to meet you.", "Good bye! How old you?", "Morning is good!"], "At 9:00 AM, 'Good morning! Nice to meet you.' is natural and polite."),
        ("easy", "Complete the sentence: 'My name _____ Anita, and I live in Pune.'", "is", ["are", "am", "were"], "'My name' is singular, so we use 'is'."),
        ("easy", "Which question asks for the cost of apples?", "How much is one kilo of apples?", ["How many is one kilo of apples?", "Who much is apples?", "Where cost one kilo?"], "Use 'How much' to ask about the price of something."),
        ("easy", "Choose the word that means 'the first meal of the day':", "Breakfast", ["Dinner", "Lunch", "Snack"], "Breakfast is eaten in the morning as the first meal."),
        ("easy", "Complete the sentence: 'Every day, she _____ to the market at 5 PM.'", "goes", ["go", "going", "gone"], "With 'she' in a daily routine (simple present), add '-es': 'goes'."),
        ("easy", "What is a polite reply when someone says 'Thank you very much'?", "You are welcome!", ["No problem not!", "Give me thank you!", "Nothing!"], "'You are welcome!' is the standard polite reply."),
        ("easy", "Choose the opposite of 'cheap':", "Expensive", ["Fresh", "Clean", "Quiet"], "'Expensive' means costing a lot of money, opposite of 'cheap'."),
        # A2 (medium) - 7
        ("medium", "Complete the sentence: 'Yesterday, we _____ fresh vegetables from the corner stall.'", "bought", ["buy", "buys", "buying"], "'Yesterday' shows past time; the past form of 'buy' is 'bought'."),
        ("medium", "Which sentence is the most polite way to ask a stranger to repeat something?", "Excuse me, could you please repeat that slowly?", ["Repeat that now!", "Tell me again fast!", "Why you speak fast?"], "'Could you please...' is polite and clear in everyday English."),
        ("medium", "Choose the word that means 'a doctor's written note for buying medicine':", "Prescription", ["Receipt", "Timetable", "Attachment"], "A prescription lists the medicines a doctor advises."),
        ("medium", "Complete the phone message: 'Riya has a mild fever, _____ she will not attend school today.'", "so", ["because", "but", "although"], "'So' connects a cause (fever) to its result (not attending school)."),
        ("medium", "At a Parent-Teacher Meeting, which question asks where your child needs help?", "Which topic does he need more practice in?", ["How much is this homework?", "When is your lunchbox?", "Why you absent?"], "'Which topic does he need more practice in?' asks clearly about study support."),
        ("medium", "Complete: 'Can I _____ this shirt if the size does not fit?'", "exchange", ["refund", "weigh", "schedule"], "'Exchange' means swapping an item for another size or product."),
        ("medium", "Complete: 'Our train was delayed _____ fifteen minutes due to rain.'", "by", ["on", "into", "under"], "We say 'delayed by [amount of time]'."),
        # B1 (hard) - 6
        ("hard", "Choose the most polite way to disagree in a team meeting:", "I see your point; however, could we check the delivery cost once more?", ["Your idea is completely wrong.", "I do not listen to this.", "Stop talking and use my plan."], "Acknowledging the other person first ('I see your point; however...') keeps discussion respectful."),
        ("hard", "Choose the correct sentence for a plan you already decided yesterday:", "I am going to start a computer course next Monday.", ["I start computer course yesterday.", "I am go to start a course.", "I will started next Monday."], "'am going to + base verb' expresses a pre-decided future plan."),
        ("hard", "What does 'double-check the invoice before the deadline' mean?", "Review the bill carefully before the final due time.", ["Delete the bill after paying.", "Send two separate bills late.", "Ask someone else to guess the total."], "'Double-check' means verify carefully; 'invoice' is a bill; 'deadline' is the final due date."),
        ("hard", "Choose the best opening for a short formal leave email:", "Dear Madam, I am writing to request one day of leave on Friday due to a family checkup.", ["Hey, I won't come Friday ok.", "Madam, give me leave now.", "Hi friend, leave for Friday thanks."], "A formal email starts with 'Dear Sir/Madam,' and states the request politely with dates."),
        ("hard", "Complete: 'I _____ for the delay in sending the attachment.'", "apologize", ["confirm", "participate", "bargain"], "'Apologize for' means saying sorry politely."),
        ("hard", "Which sentence describes a career restart clearly and confidently?", "Earlier I handled store accounts for three years, and now I am updating my digital skills to rejoin work.", ["I did nothing and want big salary.", "Before I worked maybe, now no idea.", "Please give job today."], "Stating past experience + current upskilling + goal gives a clear, confident introduction."),
    ]
    qs = []
    for i, (diff, stem, ans, dist, expl) in enumerate(proficiency_raw, 1):
        qs.append(make_mcq(f"eng-prof-{i}", "eng_proficiency", diff, stem, ans, dist, expl))

    practice_raw = [
        # Vocabulary & daily life English-to-English (20)
        ("eng_vocab_home", "easy", "What does 'tidy' mean in English?", "Clean and arranged neatly in place", ["Broken and old", "Very noisy", "Expensive to buy"], "'Tidy' means neat and organized."),
        ("eng_vocab_home", "medium", "What does 'budget' mean?", "A plan for spending and saving money wisely", ["A type of kitchen pan", "A heavy winter blanket", "A school holiday"], "A budget tracks income and planned expenses."),
        ("eng_vocab_home", "medium", "If you feel 'grateful' to a neighbor, how do you feel?", "Thankful for their help", ["Angry at the noise", "Tired from chores", "Worried about rain"], "'Grateful' means thankful."),
        ("eng_vocab_home", "easy", "What is a 'spare' key?", "An extra key kept in case the main one is lost", ["A broken lock", "A wooden door", "A heavy bag"], "'Spare' means an extra backup item."),
        ("eng_vocab_market", "easy", "What is a 'receipt'?", "A paper or digital slip showing proof of payment", ["A plastic fruit basket", "A kind of vegetable", "A price tag on milk"], "You receive a receipt after paying at the counter."),
        ("eng_vocab_market", "medium", "What does 'affordable' mean?", "Priced reasonably so it fits your budget", ["Too costly to buy", "Already expired", "Out of stock"], "'Affordable' means reasonably priced."),
        ("eng_vocab_market", "medium", "What does 'refund' mean?", "Money returned to you when you give back a damaged item", ["Standing in a queue", "Weighing apples", "Closing the shop early"], "A refund gives your money back."),
        ("eng_vocab_market", "easy", "What does 'available' mean in a shop?", "In stock and ready to buy right now", ["Completely sold out", "Broken beyond repair", "Too dark to see"], "'Available' means ready to get or use."),
        ("eng_vocab_health", "easy", "What does 'dizzy' mean?", "Feeling unsteady as if everything is spinning", ["Feeling very hungry", "Sleeping peacefully", "Speaking loudly"], "Feeling dizzy means feeling lightheaded or unbalanced."),
        ("eng_vocab_health", "medium", "What is a 'symptom'?", "A sign in your body showing you may be unwell", ["A hospital building", "A paper receipt", "A morning walk"], "Fever and cough are symptoms of illness."),
        ("eng_vocab_health", "medium", "What does 'recover' mean?", "To become healthy again after sickness", ["To catch a cold", "To skip medicine", "To forget an appointment"], "'Recover' means getting well again."),
        ("eng_vocab_health", "medium", "What is an 'allergy'?", "A bad body reaction to certain foods, dust, or medicine", ["A daily walk", "A fresh fruit", "A blood test slip"], "Always inform your doctor about any allergies."),
        ("eng_vocab_school", "easy", "What does 'absent' mean?", "Not present in class on that day", ["First in the race", "Always on time", "Reading quietly"], "'Absent' means away from class or work."),
        ("eng_vocab_school", "medium", "What does 'revise' mean before an exam?", "To study learned lessons again carefully", ["To tear out pages", "To miss the bus", "To close the library"], "'Revise' means reviewing lessons so you remember them well."),
        ("eng_vocab_school", "medium", "What does 'encourage' mean?", "To support someone and boost their confidence", ["To scold harshly", "To hide a book", "To ignore questions"], "Encouraging words help learners feel confident."),
        ("eng_vocab_school", "medium", "What is 'feedback'?", "Helpful comments on what went well and what to improve", ["A school lunchbox", "A morning bus", "A math exam date"], "Feedback guides how to improve next time."),
        ("eng_vocab_work", "medium", "What is a 'deadline'?", "The final date or time by which work must be finished", ["A phone charger", "An office chair", "A lunch break"], "Finish tasks before the deadline."),
        ("eng_vocab_work", "medium", "What does 'clarify' mean?", "To make something clear and easy to understand", ["To delete an email", "To arrive very late", "To argue loudly"], "'Clarify' removes confusion."),
        ("eng_vocab_work", "medium", "What is an 'invoice'?", "An official bill listing items or services and amount owed", ["A job interview", "A train timetable", "A spare umbrella"], "Businesses send an invoice for payment."),
        ("eng_vocab_work", "easy", "Who is a 'colleague'?", "Someone who works in the same team or organization", ["A neighbor's pet", "A bus driver on holiday", "A broken printer"], "Colleagues work together."),
        # Grammar in use & Short writing (20)
        ("eng_gram_present", "easy", "Complete: 'We _____ dinner together at 8 PM every night.'", "eat", ["eats", "eating", "ate"], "With 'we' for a daily routine, use the base verb 'eat'."),
        ("eng_gram_present", "easy", "Complete: 'He _____ the morning bus to work.'", "takes", ["take", "taking", "took"], "With 'he' in simple present, add '-s': 'takes'."),
        ("eng_gram_present", "easy", "Complete: 'They _____ English for fifteen minutes daily.'", "practise", ["practises", "practised", "practising"], "With 'they' in daily routine, use 'practise'."),
        ("eng_gram_present", "medium", "Choose the correct negative sentence:", "She does not drink coffee at night.", ["She do not drinks coffee at night.", "She not drink coffee at night.", "She does not drinks coffee at night."], "Use 'does not + base verb' with 'she'."),
        ("eng_gram_past", "easy", "Complete: 'Last Sunday, we _____ our relatives in Mysuru.'", "visited", ["visit", "visiting", "visits"], "'Last Sunday' refers to the past -> 'visited'."),
        ("eng_gram_past", "medium", "Complete: 'I _____ to the clinic yesterday afternoon.'", "went", ["go", "goed", "going"], "Past tense of 'go' is 'went'."),
        ("eng_gram_past", "medium", "Choose the correct past question:", "Did you check the expiry date?", ["Did you checked the expiry date?", "Were you check the expiry date?", "Do you checked yesterday?"], "Use 'Did + subject + base verb' ('Did you check')."),
        ("eng_gram_past", "medium", "Complete: 'She _____ a neat note for the teacher this morning.'", "wrote", ["write", "written", "writing"], "Past tense of 'write' is 'wrote'."),
        ("eng_gram_questions", "easy", "Choose the right question to locate the billing desk:", "Where is the billing counter?", ["When is the billing counter?", "Who is the billing counter?", "How many is the billing counter?"], "Use 'Where' to ask about a place."),
        ("eng_gram_questions", "easy", "Choose the right question to check clinic opening hours:", "When does the clinic open?", ["Where does the clinic open?", "Who does the clinic open?", "What price clinic open?"], "Use 'When' to ask about time."),
        ("eng_gram_questions", "medium", "Complete: 'How _____ does this packet of rice weigh?'", "much", ["many", "often", "tall"], "Use 'How much' for weight or uncountable amounts."),
        ("eng_gram_questions", "medium", "Complete: 'How _____ tablets should I take each day?'", "many", ["much", "long", "far"], "Use 'How many' for countable nouns like 'tablets'."),
        ("eng_gram_requests", "easy", "Which request is polite at a crowded counter?", "Excuse me, may I ask a quick question?", ["Move aside now!", "Answer me fast!", "Give me paper!"], "'Excuse me, may I...' is polite and respectful."),
        ("eng_gram_requests", "medium", "Complete: 'Would you _____ speaking a little more slowly?'", "mind", ["want", "like", "please"], "'Would you mind + -ing' is a polite way to ask for a favor."),
        ("eng_gram_requests", "medium", "Complete: 'Could you please _____ me the receipt?'", "give", ["gave", "giving", "gives"], "After 'Could you please', always use the base verb ('give')."),
        ("eng_gram_requests", "hard", "Choose the most polite way to reschedule a meeting:", "Would it be possible to move our call to 4 PM instead?", ["I am not coming at 2 PM.", "Change the meeting time right now.", "Why did you put 2 PM?"], "'Would it be possible to...' is warm and professional."),
        ("eng_write_messages", "easy", "Which WhatsApp note is clearest for a child's school absence?", "Hello Ma'am, Riya has a mild cold today and will stay home. Thank you.", ["No school today bye.", "Riya sick maybe tomorrow ok.", "Cold fever not coming."], "Include greeting, child's name, brief reason, and polite thank you."),
        ("eng_write_messages", "medium", "You are 10 minutes late for an appointment. What is the best short text?", "Hello, I am running 10 minutes late due to traffic. I will reach by 10:10 AM.", ["Traffic bad wait for me.", "Why is road busy today?", "I am coming sometime later."], "State how many minutes late and your expected arrival time politely."),
        ("eng_write_messages", "medium", "Choose the clearest email subject line for attaching your resume:", "Application for Office Assistant Role - Meena K.", ["Hi", "Please see file", "Resume urgent open now"], "A clear subject mentions the role and your name."),
        ("eng_write_messages", "hard", "Which closing line fits a polite request message best?", "Thank you for your time and help. Regards, Kavita.", ["Do this fast. Bye.", "Okay thanks ok.", "Send reply immediately."], "'Thank you for your time and help. Regards, ...' is courteous and clear."),
    ]
    for i, (node_id, diff, stem, ans, dist, expl) in enumerate(practice_raw, 1):
        qs.append(make_mcq(f"eng-quiz-{i}", node_id, diff, stem, ans, dist, expl))

    assert len(qs) == 60, f"Expected 60 English MCQs, got {len(qs)}"
    return qs

def main():
    out_dir = Path(__file__).resolve().parent.parent / "seed_data"
    out_dir.mkdir(parents=True, exist_ok=True)
    lessons = build_lessons()
    vocab = build_vocabulary()
    listening, role_plays = build_listening_and_roleplay()
    questions = build_60_english_questions()

    bundle = {
        "lessons": lessons,
        "vocabulary_items": vocab,
        "listening_items": listening,
        "role_play_scenarios": role_plays,
        "questions": questions,
    }
    out_path = out_dir / "english_bundle.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2, ensure_ascii=False)
    print(
        f"Generated English pack bundle: {len(lessons)} lessons, {len(vocab)} vocab items, "
        f"{len(listening)} listening items, {len(role_plays)} role-plays, {len(questions)} MCQs (incl. 20 proficiency test) -> {out_path}"
    )

if __name__ == "__main__":
    main()
