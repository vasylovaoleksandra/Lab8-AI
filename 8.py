
from openai import OpenAI
from dotenv import load_dotenv
from pathlib import Path
import os,json,csv,time,re

folder=Path(__file__).resolve().parent
load_dotenv(folder/".env")
key=os.getenv("OPENAI_API_KEY")
if not key:
    raise SystemExit("Не знайдено API-ключ")
client=OpenAI(api_key=key)
model="gpt-4o-mini"

def clean(value):
    value=value.replace(chr(42),"").replace(chr(35),"")
    value=re.sub(r"(?m)^\s*[-•]\s+","",value)
    return value.strip()

def ask(role,prompt,json_mode=False):
    options={
        "model":model,
        "messages":[
            {"role":"system","content":
             role+" Відповідай українською без Markdown, "
             "зірочок, решіток і декоративних символів."},
            {"role":"user","content":prompt}
        ],
        "temperature":0.2
    }
    if json_mode:
        options["response_format"]={"type":"json_object"}
    response=client.chat.completions.create(**options)
    value=response.choices[0].message.content or ""
    return value if json_mode else clean(value)

def planner(task):
    raw=ask(
        "Ти агент-планувальник. Тільки плануй. "
        "Поверни JSON з полем steps — списком трьох дій.",
        task,True
    )
    data=json.loads(raw)
    return [str(x) for x in data["steps"][:3]]

def executor(task,step,previous):
    return ask(
        "Ти агент-виконавець навчальних завдань про фітнес.",
        "Загальне завдання:\n"+task+
        "\nПоточна підзадача:\n"+step+
        "\nПопередні результати:\n"+previous[-2500:]
    )

def reviewer(task,result):
    return ask(
        "Ти агент-перевіряльник. "
        "Перевір повноту, логічність та можливі помилки.",
        "Завдання:\n"+task+
        "\nРезультат:\n"+result
    )

def multi_agent(task):
    started=time.perf_counter()
    plan=planner(task)
    parts=[]
    for i,step in enumerate(plan,1):
        previous="\n\n".join(parts)
        answer=executor(task,step,previous)
        parts.append("Етап "+str(i)+": "+step+"\n"+answer)
    execution="\n\n".join(parts)
    review=reviewer(task,execution)
    final=ask(
        "Ти редактор навчальних матеріалів.",
        "Об'єднай результати агентів в одну відповідь. "
        "Врахуй зауваження перевіряльника.\n"
        "Завдання:\n"+task+
        "\nРезультати:\n"+execution+
        "\nПеревірка:\n"+review
    )
    return {
        "task":task,
        "plan":plan,
        "execution":execution,
        "review":review,
        "final":final,
        "time":round(time.perf_counter()-started,2),
        "steps":len(plan)+3
    }

print("Завдання 1. Вибір задачі")
print("Підготовка навчальних матеріалів про спорт і фітнес")

print("\nЗавдання 2. Проєктування агентів")
agents=[
    ["Планувальник","Складання плану","Загальна задача","Розбити на етапи","План"],
    ["Виконавець","Виконання","План","Опрацювати етапи","Матеріал"],
    ["Перевіряльник","Контроль якості","Матеріал","Знайти недоліки","Зауваження"]
]
for row in agents:
    print(" | ".join(row))

print("\nЗавдання 3. Схема взаємодії")
scheme=(
    "Користувач\n"
    "    |\n"
    "Планувальник\n"
    "    |\n"
    "План і підзадачі\n"
    "    |\n"
    "Виконавець\n"
    "    |\n"
    "Підготовлений матеріал\n"
    "    |\n"
    "Перевіряльник\n"
    "    |\n"
    "Фінальна відповідь"
)
print(scheme)
(folder/"scheme.txt").write_text(scheme,encoding="utf-8")

print("\nЗавдання 4. Взаємодія агентів")
print("Завдання 5. Тестування")

tasks=[
    "Підготуй пояснення силових тренувань для початківців. "
    "Виділи три основні поняття та створи три тестові запитання.",

    "Підготуй навчальний матеріал про кардіотренування. "
    "Поясни їхню користь, наведи приклади й створи три запитання.",

    "Підготуй матеріал про розтяжку та відновлення. "
    "Назви основні правила та створи три контрольні запитання."
]
results=[]
for i,task in enumerate(tasks,1):
    item=multi_agent(task)
    item["number"]=i
    results.append(item)
    print("\nТест",i)
    print("Завдання:",task)
    print("План:",", ".join(item["plan"]))
    print("Результат виконавця:",item["execution"])
    print("Перевірка:",item["review"])
    print("Фінальна відповідь:",item["final"])

with open(folder/"results.csv","w",encoding="utf-8-sig",newline="") as file:
    writer=csv.writer(file)
    writer.writerow([
        "№","Завдання","План","Виконавець",
        "Перевірка","Фінальний результат"
    ])
    for row in results:
        writer.writerow([
            row["number"],row["task"],
            "\n".join(row["plan"]),
            row["execution"],row["review"],row["final"]
        ])

print("\nЗавдання 6. Порівняння одного та кількох агентів")
started=time.perf_counter()
single=ask(
    "Ти навчальний помічник із фітнесу. "
    "Виконай усе завдання самостійно.",
    tasks[0]
)
single_time=round(time.perf_counter()-started,2)
multi=results[0]
comparison=ask(
    "Ти аналітик AI-систем.",
    "Порівняй одного та кількох агентів за якістю, "
    "кількістю кроків, складністю, часом і перевіркою. "
    "Чи завжди кілька агентів доцільні?\n"
    "Один агент:\n"+single+
    "\nЧас: "+str(single_time)+
    "\nКроків: 1\n"
    "Кілька агентів:\n"+multi["final"]+
    "\nЧас: "+str(multi["time"])+
    "\nКроків: "+str(multi["steps"])+
    "\nПеревірка:\n"+multi["review"]
)
print("Один агент:",single)
print("Кілька агентів:",multi["final"])
print("Час одного:",single_time)
print("Час кількох:",multi["time"])
print("Порівняння:",comparison)

print("\nЗавдання 7. Принцип роботи MCP")
theory=(
    "MCP — Model Context Protocol. "
    "Це стандарт взаємодії AI-застосунків "
    "із зовнішніми інструментами та даними.\n"
    "MCP Client звертається до сервера.\n"
    "MCP Server надає інструменти та ресурси.\n"
    "Tool — дія з параметрами.\n"
    "Resource — джерело інформації.\n"
    "Схема: Користувач → AI-модель → MCP Client → "
    "MCP Server → Tool → Результат → AI-модель."
)
print(theory)

print("\nЗавдання 8. Демонстраційна модель MCP")
resources={
    "strength.txt":"Силові тренування розвивають м'язову силу. Приклади: присідання, випади, віджимання та вправи з гантелями.",
    "cardio.txt":"Кардіотренування розвивають витривалість. Приклади: ходьба, біг, плавання та велосипед.",
    "stretching.txt":"Розтяжка підтримує гнучкість і рухливість суглобів. Рухи виконують плавно."
}
resource_folder=folder/"resources"
resource_folder.mkdir(exist_ok=True)
for name,content in resources.items():
    (resource_folder/name).write_text(content,encoding="utf-8")

class DemoMCPServer:
    def list_tools(self):
        return [{
            "name":"read_fitness_file",
            "description":"Читання TXT-документа про спорт"
        }]
    def call_tool(self,name,arguments):
        if name!="read_fitness_file":
            return {"error":"Невідомий інструмент"}
        filename=arguments.get("filename","")
        if filename not in resources:
            return {"error":"Документ відсутній"}
        return {
            "source":filename,
            "content":(resource_folder/filename).read_text(
                encoding="utf-8"
            )
        }

class DemoMCPClient:
    def __init__(self,server):
        self.server=server
    def list_tools(self):
        return self.server.list_tools()
    def call_tool(self,name,arguments):
        return self.server.call_tool(name,arguments)

server=DemoMCPServer()
demo_client=DemoMCPClient(server)
question="Які вправи належать до силових тренувань?"

selection=ask(
    "Ти агент вибору документа. "
    "Поверни JSON із полем filename. "
    "Вибери лише один файл: strength.txt, cardio.txt, stretching.txt.",
    question,True
)
try:
    selected=json.loads(selection).get("filename","")
except json.JSONDecodeError:
    selected=""
tool_result=demo_client.call_tool(
    "read_fitness_file",{"filename":selected}
)
answer=ask(
    "Відповідай тільки за даними інструмента. "
    "Якщо інформації немає, прямо повідом про це.",
    "Запитання:\n"+question+
    "\nДані інструмента:\n"+
    json.dumps(tool_result,ensure_ascii=False)
)
print("Запитання:",question)
print("Інструмент: read_fitness_file")
print("Результат:",tool_result)
print("Відповідь:",answer)
print("Це демонстраційна імітація архітектури MCP.")

print("\nЗавдання 9. Порівняльний аналіз")
approaches=[
    ["Один агент","Простота","Менше контролю етапів","Низька"],
    ["Мультиагентна система","Спеціалізація і перевірка","Більше API-запитів","Середня"],
    ["MCP","Стандартизовані інструменти","Налаштування клієнта й сервера","Висока"]
]
for row in approaches:
    print(" | ".join(row))

analysis=ask(
    "Ти аналітик AI-систем.",
    "Порівняй одного агента, мультиагентну систему "
    "та MCP за перевагами, недоліками і складністю. "
    "Поясни, коли який підхід використовувати. "
    "Зауваж, що MCP продемонстровано імітацією.\n"
    +comparison
)
print(analysis)

report=[
    "Лабораторна робота №8",
    "Тема: Мультиагентні системи та протокол MCP",
    "Предметна область: Спорт і фітнес",
    "Мета: побудувати мультиагентну систему і дослідити MCP.",
    "Завдання 1. Підготовка навчальних матеріалів.",
    "Завдання 2. Ролі агентів."
]
for row in agents:
    report.append(" | ".join(row))
report.extend([
    "\nЗавдання 3. Схема",
    scheme,
    "\nЗавдання 4. Взаємодія агентів",
    "Планувальник → Виконавець → Перевіряльник → Редактор.",
    "\nЗавдання 5. Тестування"
])
for row in results:
    report.append(
        "\nТест "+str(row["number"])+
        "\nЗавдання: "+row["task"]+
        "\nПлан: "+", ".join(row["plan"])+
        "\nВиконавець: "+row["execution"]+
        "\nПеревірка: "+row["review"]+
        "\nВідповідь: "+row["final"]
    )
report.extend([
    "\nЗавдання 6. Порівняння",
    "Один агент: "+single,
    "Кілька агентів: "+multi["final"],
    "Час одного: "+str(single_time),
    "Час кількох: "+str(multi["time"]),
    comparison,
    "\nЗавдання 7. MCP",
    theory,
    "\nЗавдання 8. Демонстрація",
    "Використано модель клієнта, сервера та файлового інструмента.",
    "Це імітація, а не повноцінний MCP-сервер.",
    "Запитання: "+question,
    "Результат: "+json.dumps(tool_result,ensure_ascii=False),
    "Відповідь: "+answer,
    "\nЗавдання 9. Порівняння"
])
for row in approaches:
    report.append(" | ".join(row))
report.extend(["\nВисновки",analysis])

content="\n\n".join(report)
(folder/"README.md").write_text(content,encoding="utf-8")
(folder/"results.txt").write_text(content,encoding="utf-8")
(folder/"mcp_demo.json").write_text(
    json.dumps({
        "type":"MCP architecture simulation",
        "question":question,
        "selected_file":selected,
        "tool":"read_fitness_file",
        "tool_result":tool_result,
        "answer":answer
    },ensure_ascii=False,indent=2),
    encoding="utf-8"
)
(folder/".gitignore").write_text(
    ".env\n.venv/\nvenv/\n__pycache__/\n",encoding="utf-8"
)


