import type { components } from './schema.gen'

// Aliases over the generated schema, so the rest of the app never redeclares API shapes.
type Schemas = components['schemas']

export type User = Schemas['UserRead']
export type Consultant = Schemas['ConsultantRead']
export type ConsultantDetail = Schemas['ConsultantDetailRead']
export type ConsultantPage = Schemas['ConsultantPage']
export type ConsultantSkill = Schemas['ConsultantSkillRead']
export type Assignment = Schemas['AssignmentRead']
export type Skill = Schemas['SkillRead']
export type SkillPage = Schemas['SkillPage']
export type Project = Schemas['ProjectRead']
export type ProjectDetail = Schemas['ProjectDetailRead']
export type ProjectPage = Schemas['ProjectPage']
export type ProjectAssignment = Schemas['ProjectAssignmentRead']
export type MatchRequest = Schemas['RequestRead']
export type RequestPage = Schemas['RequestPage']
export type RoadmapItem = Schemas['RoadmapItemRead']
export type Roadmap = Schemas['RoadmapRead']
export type SkillCoverage = Schemas['SkillCoverageRead']
export type DemandSupply = Schemas['DemandSupplyRead']
export type CollabFlow = Schemas['CollabFlowRead']

export type Office = Schemas['ConsultantRead']['office']
export type RequestKind = Schemas['RequestRead']['kind']
export type RequestStatus = Schemas['RequestRead']['status']
