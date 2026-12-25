ApMapStationIcons = ApMapStationIcons or { generation = 0 }

local function schedule(scenario, generation)
  Game.AddSF(0.5, "ApMapStationIcons.Check", "si", scenario, generation)
end

function ApMapStationIcons.Check(scenario, generation)
  if generation ~= ApMapStationIcons.generation or Game.GetScenarioID() ~= scenario then
    return
  end

  if Blackboard.GetProp(scenario, "MAP:Acquired") ~= true then
    schedule(scenario, generation)
    return
  end

  local pending = 0
  for _, actor in ipairs(ApMapStationIcons.actors[scenario]) do
    local key = "MINIMAP:ForceVisible[" .. actor .. "]"
    if Blackboard.GetProp(scenario, key) ~= true then
      Game.ForceEntityIconVisible(actor)
      if Blackboard.GetProp(scenario, key) ~= true then
        pending = pending + 1
      end
    end
  end

  if pending > 0 then
    ApMapStationIcons.attempts = ApMapStationIcons.attempts + 1
    if ApMapStationIcons.attempts < 4 then
      schedule(scenario, generation)
    elseif Game.LogWarn then
      Game.LogWarn(0, "[ApMapStationIcons] Could not reveal " .. pending .. " icons in " .. scenario)
    end
  end
end

function ApMapStationIcons.Install(actors)
  ApMapStationIcons.actors = actors
  if ApMapStationIcons.installed or not Game.ForceEntityIconVisible then
    return
  end
  local on_load = Scenario.OnLoadScenarioFinished
  Scenario.OnLoadScenarioFinished = function(...)
    local result = on_load(...)
    local scenario = Game.GetScenarioID()
    ApMapStationIcons.generation = ApMapStationIcons.generation + 1
    ApMapStationIcons.attempts = 0
    if ApMapStationIcons.actors[scenario] then
      schedule(scenario, ApMapStationIcons.generation)
    end
    return result
  end
  ApMapStationIcons.installed = true
end
