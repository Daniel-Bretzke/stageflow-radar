import unittest
from radar.filters import RawJob, extract_matched_stack, is_morning_incompatible, is_relevant_job


class TestRadarFilters(unittest.TestCase):
    def test_accepts_remote_tech_internship(self):
        job = RawJob(
            uid="gh:1",
            company="Tech Co",
            role="Estagio Desenvolvedor Full-Stack",
            platform="GitHub",
            work_mode="REMOTO",
            job_url="https://example.com/1",
            stack="TypeScript, React, Node.js",
            notes="",
            raw_text="Vaga 100% remota, horario flexivel a tarde",
        )
        ok, reason = is_relevant_job(job)
        self.assertTrue(ok)
        self.assertEqual(reason, "ok")

    def test_rejects_morning_schedule(self):
        self.assertTrue(is_morning_incompatible("Horario de estagio das 09h as 15h"))
        self.assertTrue(is_morning_incompatible("Turno da manha obrigatorio"))
        self.assertFalse(is_morning_incompatible("Horario das 14h as 20h"))

        job = RawJob(
            uid="gh:2",
            company="Morning Corp",
            role="Estagio Python",
            platform="GitHub",
            work_mode="REMOTO",
            job_url="https://example.com/2",
            stack="Python",
            notes="",
            raw_text="Estagio remoto das 09h00 as 15h00",
        )
        ok, reason = is_relevant_job(job)
        self.assertFalse(ok)
        self.assertEqual(reason, "morning_schedule_conflict")

    def test_rejects_senior_roles(self):
        job = RawJob(
            uid="gh:3",
            company="Big Co",
            role="Desenvolvedor Senior React",
            platform="GitHub",
            work_mode="REMOTO",
            job_url="https://example.com/3",
            stack="React, TypeScript",
            notes="",
            raw_text="5 anos de experiencia",
        )
        ok, reason = is_relevant_job(job)
        self.assertFalse(ok)
        self.assertEqual(reason, "senior_role")

    def test_extract_stack_deduplicates(self):
        stack = extract_matched_stack("Usamos TypeScript, React, Node, NodeJS e PostgreSQL no backend.")
        self.assertIn("TypeScript", stack)
        self.assertIn("React", stack)
        self.assertIn("Node.js", stack)
        self.assertIn("PostgreSQL", stack)
        self.assertEqual(stack.count("Node.js"), 1)


if __name__ == "__main__":
    unittest.main()
