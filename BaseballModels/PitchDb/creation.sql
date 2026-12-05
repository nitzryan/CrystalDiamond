CREATE TABLE Output_PitchValueAggregation (
	"model" INTEGER NOT NULL,
	"gameId" INTEGER NOT NULL,
	"pitchId" INTEGER NOT NULL,
	"ModelYear" INTEGER NOT NULL,
	"Year" INTEGER NOT NULL,
	"LevelId" INTEGER NOT NULL,
	"mlbId" INTEGER NOT NULL,

	-- Stuff
	"stuffCalledStrike" REAL NOT NULL,
	"stuffBall" REAL NOT NULL,
	"stuffHBP" REAL NOT NULL,
	"stuffSwing" REAL NOT NULL,

	"stuffWhiff" REAL NOT NULL,
	"stuffFoul" REAL NOT NULL,
	"stuffInPlay" REAL NOT NULL,

	"stuffInPlayExpected" REAL NOT NULL,
	"stuffWildPitch" REAL NOT NULL,

	-- Combined
	"combinedCalledStrike" REAL NOT NULL,
	"combinedBall" REAL NOT NULL,
	"combinedHBP" REAL NOT NULL,
	"combinedSwing" REAL NOT NULL,

	"combinedWhiff" REAL NOT NULL,
	"combinedFoul" REAL NOT NULL,
	"combinedInPlay" REAL NOT NULL,

	"combinedInPlayExpected" REAL NOT NULL,
	"combinedWildPitch" REAL NOT NULL,

	"stuffRuns" REAL NOT NULL,
	"combinedRuns" REAL NOT NULL,
	"stuffBinRuns" REAL,
	"locBinRuns" REAL,
	"sitBinRuns" REAL,

	PRIMARY KEY("model", "gameId", "pitchId", "ModelYear")
);

CREATE INDEX idx_Output_PitchValueAggregation ON Output_PitchValueAggregation
(
	"gameId", "pitchId", "model"
);

CREATE TABLE Models_PitchValue
(
	"Id" INTEGER NOT NULL,
	"Name" TEXT NOT NULL,

	PRIMARY KEY("Id")
);

CREATE TABLE ModelTrainingHistory_PitchValue
(
	"ModelId" INTEGER NOT NULL,
	"Year" INTEGER NOT NULL,
	"ModelRun" INTEGER NOT NULL,
	
	"TestStuffResult" REAL NOT NULL,
	"TestStuffSwing" REAL NOT NULL,
	"TestStuffInplay" REAL NOT NULL,
	"TestStuffWildPitch" REAL NOT NULL,
	"TestCombinedResult" REAL NOT NULL,
	"TestCombinedSwing" REAL NOT NULL,
	"TestCombinedInplay" REAL NOT NULL,
	"TestCombinedWildPitch" REAL NOT NULL,
	
	"ValSeenStuffResult" REAL NOT NULL,
	"ValSeenStuffSwing" REAL NOT NULL,
	"ValSeenStuffInplay" REAL NOT NULL,
	"ValSeenStuffWildPitch" REAL NOT NULL,
	"ValSeenCombinedResult" REAL NOT NULL,
	"ValSeenCombinedSwing" REAL NOT NULL,
	"ValSeenCombinedInplay" REAL NOT NULL,
	"ValSeenCombinedWildPitch" REAL NOT NULL,

	"ValUnseenStuffResult" REAL NOT NULL,
	"ValUnseenStuffSwing" REAL NOT NULL,
	"ValUnseenStuffInplay" REAL NOT NULL,
	"ValUnseenStuffWildPitch" REAL NOT NULL,
	"ValUnseenCombinedResult" REAL NOT NULL,
	"ValUnseenCombinedSwing" REAL NOT NULL,
	"ValUnseenCombinedInplay" REAL NOT NULL,
	"ValUnseenCombinedWildPitch" REAL NOT NULL,

	PRIMARY KEY("ModelId", "Year", "ModelRun")
);

CREATE TABLE "PlayersInTrainingData" (
	"mlbId" INTEGER NOT NULL,
	"modelId" INTEGER NOT NULL,
	"Year" INTEGER NOT NULL,
	"modelRun" INTEGER NOT NULL,
	"isTrain" INTEGER NOT NULL,
	PRIMARY KEY ("mlbId", "modelId", "Year", "modelRun")
);

CREATE TABLE YearLeagueDeviations
(
	"ModelId" INTEGER NOT NULL,
	"Year" INTEGER NOT NULL,

	"Balls" INTEGER NOT NULL,
	"Strikes" INTEGER NOT NULL,

	"StuffDev" REAL NOT NULL,

	PRIMARY KEY("ModelId", "Year", "Balls", "Strikes")
);

CREATE TABLE YearPitcherDeviations
(
    "ModelId" INTEGER NOT NULL,
    "Year" INTEGER NOT NULL,

    "ScoreDev" REAL NOT NULL,
    "MeanCountDev" REAL NOT NULL,
    "NumQualified" INTEGER NOT NULL,

    PRIMARY KEY("ModelId", "Year")
);

-- Pitcher/Game Model Runs
CREATE TABLE PitcherStuff
(
	"MlbId" INTEGER NOT NULL,
	"Year" INTEGER NOT NULL,
	"Month" INTEGER NOT NULL,
	"ModelId" INTEGER NOT NULL,
	"GameId" INTEGER NOT NULL,
	"PitchType" INTEGER NOT NULL,
	"Scenario" INTEGER NOT NULL,

	"NumPitches" INTEGER NOT NULL,
	"NumStuffPitches" INTEGER NOT NULL,
	"CountLeverage" REAL NOT NULL,

	"PitchPlus" REAL NOT NULL,
	"ActualPlus" REAL NOT NULL,
	"StuffPlus" REAL NOT NULL,
    "LocationPlus" REAL NOT NULL,
    "SituationPlus" REAL NOT NULL,

	"Vel" REAL NOT NULL,
	"BreakHoriz" REAL NOT NULL,
	"BreakVert" REAL NOT NULL,

	PRIMARY KEY("MlbId", "Year", "Month", "ModelId", "PitchType", "Scenario", "GameId")
);

CREATE TABLE PitcherStatcastMonth
(
    "MlbId" INTEGER NOT NULL,
    "Year" INTEGER NOT NULL,
    "Month" INTEGER NOT NULL,
	"ModelId" INTEGER NOT NULL,

    "IsValid" INTEGER NOT NULL,

    "Stuff" REAL NOT NULL,
    "Pitch" REAL NOT NULL,
    "Actual" REAL NOT NULL,
	"Smoothed" REAL NOT NULL,
    "NumPitches" INTEGER NOT NULL,

    "StuffFastball" REAL,
    "PitchFastball" REAL,
    "ActFastball" REAL,
	"SmoothedFastball" REAL,
    "NumFastballs" INTEGER NOT NULL,

    "StuffBreaking" REAL,
    "PitchBreaking" REAL,
    "ActBreaking" REAL,
	"SmoothedBreaking" REAL,
    "NumBreaking" INTEGER NOT NULL,

    "StuffChangeup" REAL,
    "PitchChangeup" REAL,
    "ActChangeup" REAL,
	"SmoothedChangeup" REAL,
    "NumChangeup" INTEGER NOT NULL,

    PRIMARY KEY("MlbId", "Year", "Month", "ModelId")
);

CREATE INDEX idx_PitcherStuffGame ON PitcherStuff
(
	"MlbId", "GameId", "PitchType", "Scenario"
);

CREATE TABLE PitchValue
(
	-- Primary Key
	"ModelId" INTEGER NOT NULL,
	"GameId" INTEGER NOT NULL,
	"PitchId" INTEGER NOT NULL,

	-- For runtime lookup
	"PitcherId" INTEGER NOT NULL,

	-- Values
	"StuffPlus" REAL NOT NULL,
	"StuffRuns" REAL NOT NULL,
	
	"PitchPlus" REAL NOT NULL,
	"PitchRuns" REAL NOT NULL,

	PRIMARY KEY("ModelId", "GameId", "PitchId")
);

CREATE INDEX idx_PitchValue_PitcherId ON PitchValue
(
	"PitcherId", "GameId", "PitchId", "ModelId"
);

-- Min/Max/Average for different scenarios/outcomes to allow for better plotting
CREATE TABLE PitchModelResultBasis
(
	"Year" INTEGER NOT NULL,
	"ModelId" INTEGER NOT NULL,
	"CountBalls" INTEGER NOT NULL,
	"CountStrikes" INTEGER NOT NULL,
	"OutputType" INTEGER NOT NULL,

	"Min" REAL NOT NULL,
	"Perc5" REAL NOT NULL,
	"Avg" REAL NOT NULL,
	"Median" REAL NOT NULL,
	"Perc95" REAL NOT NULL,
	"Max" REAL NOT NULL,

	PRIMARY KEY("Year", "ModelId", "CountBalls", "CountStrikes", "OutputType")
);

CREATE TABLE SituationValues
(
    "ModelId" INTEGER NOT NULL,
    "Year" INTEGER NOT NULL,
    "PitchClass" INTEGER NOT NULL,
	"IsSameHand" INTEGER NOT NULL,
    "Balls" INTEGER NOT NULL,
    "Strikes" INTEGER NOT NULL,

    "NumPitches" INTEGER NOT NULL,
    "NumStuffPitches" INTEGER NOT NULL,

    "LocMean" REAL NOT NULL,
    "StuffMean" REAL NOT NULL,
    "SitRuns" REAL NOT NULL,
	"BiasRuns" REAL NOT NULL,
	"ModelSd" REAL NOT NULL,
    "ModelRuns" REAL NOT NULL,
    "ActualRuns" REAL NOT NULL,

    PRIMARY KEY("ModelId", "Year", "PitchClass", "IsSameHand", "Balls", "Strikes")
);