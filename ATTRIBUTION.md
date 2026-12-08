# Data sources and licences

## Anatomy meshes

* **Z-Anatomy – The libre 3D atlas of anatomy** (Gauthier Kervyn, Marcin Zielinski),
  CC BY-SA 4.0. https://github.com/Z-Anatomy/Models-of-human-anatomy
  Used: `Z-Anatomy.zip` → `Startup.blend` (head/neck muscles, skull bones, teeth,
  cartilages, eyes).
* Z-Anatomy's models are derived from **BodyParts3D**, © The Database Center for
  Life Science (DBCLS), licensed under CC BY 4.0 (current licence; older releases
  were CC BY-SA 2.1 Japan). https://dbarchive.biosciencedbc.jp/en/bodyparts3d/
  The BodyParts3D 4.0 OBJ archive was also downloaded and inspected
  (`data/raw/bodyparts3d`); it lacks the facial and masticatory muscles, so the
  Z-Anatomy data was used to build the models.

Required credit line:

> Anatomy data: Z-Anatomy (CC BY-SA 4.0), based on BodyParts3D, © The Database
> Center for Life Science, licensed under CC Attribution 4.0 International.

## Licence of what this project produces

Everything under `deliverables/` (meshes, normal/AO maps, ID maps, renders) and
`data/work/` is a derivative of Z-Anatomy and is therefore distributed under
**CC BY-SA 4.0** with the credit line above.

The scripts in `scripts/` and the configs in `config/` are original work; choose a
licence for them before publishing the repository (e.g. MIT).
