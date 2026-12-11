"""make_car_world.py - track_world.sdf'ten track_world_car.sdf uretir (statik araba ekler)."""
s = open("worlds/track_world.sdf").read()
araba = """    <include>
      <name>araba</name>
      <uri>https://fuel.gazebosim.org/1.0/OpenRobotics/models/Hatchback blue</uri>
      <pose>5 10 0 0 0 1.5708</pose>
      <static>true</static>
    </include>
  </world>"""
assert s.count("</world>") == 1
open("worlds/track_world_car.sdf", "w").write(s.replace("  </world>", araba) if "  </world>" in s else s.replace("</world>", araba))
print("worlds/track_world_car.sdf yazildi")
