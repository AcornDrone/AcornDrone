from . import execute

class AiDAO:
    @staticmethod
    def insert_image(conn, orig_id, area_id, orig_path, clean_path, det_path):
        sql = """
            INSERT INTO image (orig_id, area_id, orig_path, clean_path, det_path)
            VALUES (:orig_id, :area_id, :orig_path, :clean_path, :det_path)
        """
        return execute(
            conn,
            sql,
            orig_id=orig_id,
            area_id=area_id,
            orig_path=orig_path,
            clean_path=clean_path,
            det_path=det_path,
        )
    
    @staticmethod
    def insert_detection(conn, orig_id, wet_cls, box):
        x1, y1, x2, y2 = box["bbox"]
        sql="""
        INSERT INTO detection (orig_id, obj_cls, wet_cls, confidence, mAP, f1_score, x1, y1, x2, y2)
        VALUES (:orig_id, :obj_cls, :wet_cls, :confidence, 0, 0, :x1, :y1, :x2, :y2)
        """
        return execute(
            conn,
            sql,
            orig_id=orig_id,
            obj_cls=box["class_id"],
            wet_cls=wet_cls,
            confidence=box["confidence"],
            x1=x1,
            y1=y1,
            x2=x2,
            y2=y2,
        )

    @staticmethod
    def delete_image(conn, orig_id):
        sql="""
        DELETE FROM image WHERE orig_id = :orig_id
        """
        return execute(conn, sql, orig_id=orig_id)